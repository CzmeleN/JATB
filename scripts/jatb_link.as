// Current frame sent to client:
// {
//     int32    FrameId
//     int32    RaceTime              [ms]
//     uint32   CurCheckpointCount
//     int32    RaceFinished          [0/1]
//<----int32    GameState             [TM::GameState]---->
//     float32  Position[3]           [m]
//     float32  Velocity[3]           [m/s]
//     float32  CurrentLocalSpeed[3]  [m/s]
//     float32  Rotation[9]
//     float32  AngularSpeed[3]
//     int32    Gear
//     float32  TurningRate
//     int32    WallContactTicks
// }
// sum = 4 + 4 + 4 + 4 + 12 + 12 + 12 + 36 + 12 + 4 + 4 + 4 = 112 bytes
// port is set via /configstring="set jatb_port <port>"

// Frame received from client:
// {
//     uint8   Type
//     uint16  Len
//     uint8   Payload[Len]
// }
// Types:
// 1 SET_GAS    int32 accel [-65536, 65536]  : 4B
// 2 SET_STEER  int32 steer [-65536, 65536]  : 4B
// 3 RESTART                                 : 0B
// 4 EXECUTE    console command              : ?B
// 5 STEP       release the paused game      : 0B
// 6 RELEASE    stop pausing until restart   : 0B
enum MsgType {
    SetGas   = 1,
    SetSteer = 2,
    Restart  = 3,
    Execute  = 4,
    Step     = 5,
    Release  = 6
}
const int DECISION_MS = 50;
const uint64 STEP_TIMEOUT_MS = 5000;
bool waitingForStep = false;
bool restartRequested = false;
bool released = false;
SimulationState@ startState = null;

int frameId = 0;
int prevTimestamp = -2137000;
int pendingType = -1; // waiting for header
uint pendingLen = 0;
array<string> commQueue;
bool raceFinished = false;
int wallContactTicks = 0;

Net::Socket@ server = null;
Net::Socket@ client = null;

const string HOST = "127.0.0.1";
uint16 PORT;

void ResetConnState() {
    pendingType = -1;
    pendingLen = 0;
}

void OnCheckpointCountChanged(SimulationManager@ sim, int current, int target) {
    if (current == target) {
        raceFinished = true;
        sim.PreventSimulationFinish();
    }
}

void HandleMessages() {
    while (@client !is null) {
        if (pendingType < 0) {
            if (client.Available < 3) {
                return;
            }

            pendingType = client.ReadUint8();
            pendingLen = client.ReadUint16();
        }

        if (client.Available < pendingLen) {
            return; // retry
        }

        Dispatch(pendingType, pendingLen);
        pendingType = -1;
    }
}

void Dispatch(int type, uint len) {
    if (((type == MsgType::SetGas || type == MsgType::SetSteer) && len != 4) ||
        ((type == MsgType::Restart || type == MsgType::Step) && len != 0)) {
        if (len > 0) {
            client.ReadBytes(len);
        }

        log("JATB bad length " + len + " for type " + type, Severity::Warning);

        return;
    }

    auto@ sim = GetSimulationManager();

    switch (type) {
        case MsgType::SetGas: {
            const int gas = client.ReadInt32();

            if (sim.InRace) {
                sim.SetInputState(InputType::Gas, Math::Clamp(gas, -65536, 65536));
                sim.SetInputState(InputType::Up, gas < 0 ? 1 : 0);
            }

            break;
        }
        case MsgType::SetSteer: {
            const int steer = client.ReadInt32();

            if (sim.InRace) {
                sim.SetInputState(InputType::Steer, Math::Clamp(steer, -65536, 65536));
            }

            break;
        }
        case MsgType::Execute: {
            commQueue.Add(client.ReadString(len));

            break;
        }
        case MsgType::Step: {
            waitingForStep = false;

            break;
        }
        case MsgType::Release: {
            released = true;
            waitingForStep = false;

            break;
        }
        case MsgType::Restart: {
            waitingForStep = false;
            restartRequested = true;
            released = false;

            break;
        }
        default: {
            if (len > 0) {
                client.ReadBytes(len);
            }

            log("JATB unknown message type " + type, Severity::Warning);

            break;
        }
    }
}

void Init() {
    if (@server is null) {
        @server = Net::Socket();

        log("Opened JATB socket on " + PORT);

        if (server.Listen(HOST, PORT)) {
            log("JATB listening on 127.0.0.1:" + PORT);
        } else {
            log("JATB cannot listen on port " + PORT, Severity::Error);
            @server = null;
        }
    }
}

bool WriteVec3(const vec3&in v) {
    return client.Write(v.x) && client.Write(v.y) && client.Write(v.z);
}

bool IsLockstepOn() {
    return GetVariableDouble("jatb_lockstep") != 0;
}

void WaitForStep() {
    waitingForStep = true;
    const uint64 start = Time::Now;
    while (waitingForStep && @client !is null) {
        HandleMessages();
        if (Time::Now - start > STEP_TIMEOUT_MS) {
            log("JATB step timeout, releasing the game", Severity::Warning);
            waitingForStep = false;
        }
    }
}

void DoRequestedRestart(SimulationManager@ sim) {
    if (!restartRequested) {
        return;
    }

    restartRequested = false;
    if (!sim.InRace) {
        log("JATB restart requested outside a race, ignored", Severity::Warning);
        return;
    }

    sim.SetInputState(InputType::Gas, 0);
    sim.SetInputState(InputType::Up, 0);
    sim.SetInputState(InputType::Steer, 0);
    raceFinished = false;
    wallContactTicks = 0;

    if (@startState !is null) {
        sim.RewindToState(startState);
    } else {
        sim.GiveUp();
    }
}

void OnRunStep(SimulationManager@ sim) {
    if (@client is null || !sim.InRace) {
        return;
    }

    if (sim.RaceTime <= 0) {
        raceFinished = false;
    }

    HandleMessages();
    if (restartRequested) {
        DoRequestedRestart(sim);
        return;
    }

    if (sim.RaceTime == -10 && @startState is null) {
        @startState = sim.SaveState();
    }

    auto@ dyna = sim.Dyna;
    auto@ car = sim.SceneVehicleCar;
    auto@ state = dyna.CurrentState;
    const mat3 rot = state.Location.Rotation;
    const bool isFinished = raceFinished || sim.PlayerInfo.RaceFinished || sim.TickTime > sim.RaceTime;

    int now = int(sim.RaceTime);
    // simulate timestamps after finishing
    if (isFinished && sim.RaceTime > 0) {
        now = prevTimestamp + 10;
    }
    prevTimestamp = now;

    if (car.HasAnyLateralContact) {
        wallContactTicks++;
    }

    bool ok = client.Write(frameId);
    ok = ok && client.Write(now);
    ok = ok && client.Write(sim.PlayerInfo.CurCheckpointCount);
    ok = ok && client.Write(int(isFinished ? 1 : 0));
    ok = ok && WriteVec3(state.Location.Position);
    ok = ok && WriteVec3(state.LinearSpeed);
    ok = ok && WriteVec3(car.CurrentLocalSpeed);
    ok = ok && WriteVec3(rot.x) && WriteVec3(rot.y) && WriteVec3(rot.z);
    ok = ok && WriteVec3(state.AngularSpeed);
    ok = ok && client.Write(int(car.CarEngine.Gear));
    ok = ok && client.Write(car.TurningRate);
    ok = ok && client.Write(wallContactTicks);

    if (!ok) {
        log("JATB client disconnected");
        @client = null;
        ResetConnState();
    }

    frameId++;
    if (sim.RaceTime % DECISION_MS == 0) {
        wallContactTicks = 0;
    }
    if (IsLockstepOn() && !released && sim.RaceTime >= 0 && sim.RaceTime % DECISION_MS == 0 && !isFinished) {
        WaitForStep();
    }
}

// keep Accept here because it's non-blocking
// everything in here works in menus and changing maps is better in here
void Render() {
    if (@server is null) {
        return;
    }

    auto@ s = server.Accept(0);

    if (@s !is null) {
        @client = s;
        client.NoDelay = true;
        ResetConnState();
        log ("JATB client conneted " + client.RemoteIP);
    }

    HandleMessages();
    DoRequestedRestart(GetSimulationManager());

    for (uint i = 0; i < commQueue.Length; i++) {
        ExecuteCommand(commQueue[i]);
    }
    commQueue.Clear();
}

void Main() {
    RegisterVariable("jatb_port", 0);
    RegisterVariable("jatb_lockstep", 0);
    PORT = uint16(GetVariableDouble("jatb_port"));
    Init();
}

PluginInfo@ GetPluginInfo() {
    PluginInfo info;
    info.Author = "JATB";
    info.Name = "JATB Link";
    info.Description = "Communicate with a Linux client";
    info.Version = "0.1";
    return info;
}
