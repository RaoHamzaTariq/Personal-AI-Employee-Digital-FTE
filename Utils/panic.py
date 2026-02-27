import sys
import argparse
from pathlib import Path

def trigger_panic(vault_path: Path, reason: str):
    print(f"🚨 PANIC TRIGGERED: {reason}")
    stop_file = vault_path / "Config" / "EMERGENCY_STOP"
    stop_file.write_text(f"Timestamp: {datetime.now().isoformat()}\nReason: {reason}")
    print("EMERGENCY_STOP signal deployed. All systems should halt on next heartbeat.")

def isolate_component(vault_path: Path, component_id: str):
    print(f"🛡️ ISOLATING COMPONENT: {component_id}")
    isolate_file = vault_path / "Config" / f"ISOLATE_{component_id.upper()}"
    isolate_file.touch()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="HamzAI Emergency Controls")
    parser.add_argument("--panic", type=str, help="Trigger full system stop with reason")
    parser.add_argument("--isolate", type=str, help="Isolate a specific component")
    
    args = parser.parse_args()
    v_path = Path("AI_Employee_Vault")
    
    if args.panic:
        trigger_panic(v_path, args.panic)
    elif args.isolate:
        isolate_component(v_path, args.isolate)
    else:
        parser.print_help()
