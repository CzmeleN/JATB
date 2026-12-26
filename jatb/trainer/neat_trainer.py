import math
import json
import os
import random
from jatb.neat import ConnectionGene, Genome, InnovationTracker, NodeGene, NodeType, Speciation, Reproducer
from jatb.scheduler import IScheduler, GameResult
from .Itrainer import ITrainer
from tqdm import tqdm
from ..policy import NeatPolicy
from collections.abc import Sequence

class NeatTrainer(ITrainer):
    def _save_training(self) -> None:
        data = {
            "population_size": self.population_size,
            "tracker": self.tracker.to_dict(),
            "genomes": [genome.to_dict() for genome in self.genomes],
            "best_fitness": self.best_fitness,
            "opt_best_genome": self.opt_best_genome.to_dict() if self.opt_best_genome is not None else None,
            "compatibility_threshold": self.speciation.compatibility_threshold,
        }
        with open(self.save_path, "w") as f:
            json.dump(data, f)

    @staticmethod
    def load_best_genome(path: str) -> Genome:
        with open(path) as f:
            data = json.load(f)

        best_genome = data.get("opt_best_genome")
        if best_genome is None:
            raise ValueError(f"{path} doesn't contain opt_best_genome")
        return Genome.from_dict(best_genome)

    def _try_load_training(self, continue_training: bool, load_path: str) -> None: 
        if not continue_training or not os.path.exists(load_path):
            return

        with open(load_path) as f:
            data = json.load(f)

        self.population_size = data["population_size"]
        self.tracker = InnovationTracker.from_dict(data["tracker"])
        self.genomes = [Genome.from_dict(genome) for genome in data["genomes"]]
        self.best_fitness = data["best_fitness"]
        best_genome = data["opt_best_genome"]
        self.opt_best_genome = Genome.from_dict(best_genome) if best_genome is not None else None
        self._restore_node_ids()
        threshold = data.get("compatibility_threshold")
        if threshold is not None:
            self.speciation.compatibility_threshold = threshold

    def _restore_node_ids(self) -> None:
        nodes = self.genomes[0].node_gene_by_node_id.values() 
        
        self.input_ids = sorted(n.id for n in nodes if n.type == NodeType.INPUT)
        self.bias_id = next(n.id for n in nodes if n.type == NodeType.BIAS)
        self.output_ids = sorted(n.id for n in nodes if n.type == NodeType.OUTPUT)
        self.source_ids = self.input_ids + [self.bias_id]
    
    def _create_policies(self) -> Sequence[NeatPolicy]:
        return [NeatPolicy(genome, self.input_ids, self.bias_id, self.output_ids) for genome in self.genomes]


    def _create_initial_genome(self, nodes: list[NodeGene], neutral_ids: set[int]) -> Genome:
        genome = Genome()
        for node in nodes:
            genome.add_node(node)

        for in_node in self.source_ids:
            for out_node in self.output_ids:
                genome.add_connection(ConnectionGene(
                    in_node=in_node,
                    out_node=out_node,
                    weight=0.0 if neutral_ids.__contains__(in_node) else random.uniform(-1.0, 1.0),
                    enabled=True,
                    innovation=self.tracker.get_innovation(in_node, out_node),
                ))
        return genome

    def _create_initial_genomes(self, num_inputs: int, num_outputs: int, neutral_inputs: list[bool]) -> list[Genome]:
        self.input_ids = [self.tracker.new_node_id() for _ in range(num_inputs)]
        self.bias_id = self.tracker.new_node_id()
        self.output_ids = [self.tracker.new_node_id() for _ in range(num_outputs)]
        self.source_ids = self.input_ids + [self.bias_id]
        neutral_ids = {node_id for node_id, neutral in zip(self.input_ids, neutral_inputs) if neutral}

        nodes = (
            [NodeGene(i, NodeType.INPUT) for i in self.input_ids]
            + [NodeGene(self.bias_id, NodeType.BIAS)]
            + [NodeGene(o, NodeType.OUTPUT) for o in self.output_ids]
        )

        # prealocate innovations
        for in_node in self.source_ids:
            for out_node in self.output_ids:
                self.tracker.create_innovation(in_node, out_node)

        return [self._create_initial_genome(nodes, neutral_ids) for _ in range(self.population_size)]

    def _load_genomes(self, continue_training: bool, load_path: str) -> None:
        self.genomes: list[Genome] = []
        self._try_load_training(continue_training, load_path)

        if self.genomes == []: 
            self.population_size: int = 150
            self.tracker: InnovationTracker = InnovationTracker()
            self.genomes = self._create_initial_genomes(self.scheduler.get_input_size(),
                                                        self.scheduler.get_output_size(),
                                                        self.scheduler.get_neutral_inputs())

        self._check_network_size()

    def _check_network_size(self) -> None:
        """the saved genomes must match the input and output handlers used now"""
        if len(self.input_ids) != self.scheduler.get_input_size() or len(self.output_ids) != self.scheduler.get_output_size():
            raise ValueError(f"Error: genomes have {len(self.input_ids)} inputs and {len(self.output_ids)} outputs")
    
    def _remember_best(self, fitnesses: list[float]) -> None:
        best_id = max(range(len(fitnesses)), key=lambda i: fitnesses[i])
        self.best_fitness = fitnesses[best_id]
        self.opt_best_genome = self.genomes[best_id].copy()
    
    def __init__(self,
                 scheduler: IScheduler,
                 epochs: int,
                 save_path: str,
                 continue_training: bool, 
                 load_path: str
                 ) -> None:
        super().__init__(scheduler)
        self.epochs: int = epochs 
        self.save_path: str = save_path
        self.opt_best_genome: Genome | None = None 
        self.best_fitness: float = -math.inf
        self.speciation = Speciation()
        self._load_genomes(continue_training, load_path)
        
        self.reproducer = Reproducer(self.tracker)
    
    def train(self) -> None:
        for epoch in tqdm(range(self.epochs), desc="epochs", dynamic_ncols=True):
            results: Sequence[GameResult] = self.scheduler.run_games(self._create_policies())
            fitnesses = [r.total_reward for r in results]
            self._remember_best(fitnesses) 
            
            all_species, offspring_count = self.speciation(self.genomes, fitnesses, self.population_size)

            finished = [r for r in results if r.finished]
            best_time = min((r.race_time_ms for r in finished), default=None)
            time_text = f"{best_time / 1000:.2f}s" if best_time else "-"
            tqdm.write(f"epoch {epoch:4d} | best {max(fitnesses):9.2f} | mean {sum(fitnesses) / len(fitnesses):9.2f} | "
                       f"species {len(all_species):3d} | finished {len(finished):3d}/{len(results)} | time {time_text:>7}")
            
            self.genomes = self.reproducer(self.genomes, all_species, offspring_count, fitnesses, self.population_size)
            self._save_training()
            
