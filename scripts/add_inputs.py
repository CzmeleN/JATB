"""
    Adds input nodes to every genome of a NEAT training save and connects every input
    to every output it is not connected to yet, with weight 0, so the networks behave the same.
    With 0 new inputs it only connects the inputs that are already there.

    Usage: poetry run python scripts/add_inputs.py <NEAT training save file> <number of new inputs>
"""

import json
import sys

from jatb.neat import ConnectionGene, Genome, InnovationTracker, NodeGene, NodeType


def extend(genome_data: dict, new_ids: list[int], tracker: InnovationTracker) -> dict:
    genome = Genome.from_dict(genome_data)
    for node_id in new_ids:
        genome.add_node(NodeGene(node_id, NodeType.INPUT))

    nodes = genome.node_gene_by_node_id.values()
    input_ids = [n.id for n in nodes if n.type == NodeType.INPUT]
    output_ids = [n.id for n in nodes if n.type == NodeType.OUTPUT]
    existing_edges = {(c.in_node, c.out_node) for c in genome.connection_by_innovation_id.values()}

    for input_id in input_ids:
        for output_id in output_ids:
            if (input_id, output_id) in existing_edges:
                continue
            genome.add_connection(ConnectionGene(
                in_node=input_id,
                out_node=output_id,
                weight=0.0,
                enabled=True,
                innovation=tracker.get_or_create_innovation(input_id, output_id),
            ))
    return genome.to_dict()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, count = sys.argv[1], int(sys.argv[2])

    with open(path) as f:
        data = json.load(f)

    # new ids are bigger than all existing ones, so the new inputs come last, as in the input handler
    tracker = InnovationTracker.from_dict(data["tracker"])
    new_ids = [tracker.new_node_id() for _ in range(count)]

    data["genomes"] = [extend(genome, new_ids, tracker) for genome in data["genomes"]]
    if data["opt_best_genome"] is not None:
        data["opt_best_genome"] = extend(data["opt_best_genome"], new_ids, tracker)
    data["tracker"] = tracker.to_dict()

    with open(path, "w") as f:
        json.dump(data, f)
