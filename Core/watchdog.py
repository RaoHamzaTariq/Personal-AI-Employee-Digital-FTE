import subprocess
import time
import logging
import sys
from pathlib import Path
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [Watchdog] %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("AI_Employee_Vault/Logs/watchdog.log")
    ]
)
logger = logging.getLogger("HamzAI.Watchdog")

PROCESSES = {
    "orchestrator": "python orchestrator.py --daemon",
    # Add other critical standalone sentinels if they run outside orchestrator threading
}

class HamzWatchdog:
    def __init__(self):
        self.procs = {}
        self.vault_path = Path("AI_Employee_Vault")
        self.vault_path.mkdir(parents=True, exist_ok=True)
        (self.vault_path / "Logs").mkdir(exist_ok=True)

    def start_process(self, name, cmd):
        logger.info(f"Starting {name}: {cmd}")
        return subprocess.Popen(cmd.split())

    def run(self):
        logger.info("HamzAI Watchdog ACTIVE - Monitoring system health...")
        
        while True:
            for name, cmd in PROCESSES.items():
                if name not in self.procs or self.procs[name].poll() is not None:
                    if name in self.procs:
                        logger.warning(f"PROCESS CRASHED: {name} (Exit code: {self.procs[name].returncode})")
                    
                    self.procs[name] = self.start_process(name, cmd)
                    logger.info(f"Process {name} restarted (PID: {self.procs[name].pid})")

            # Check for emergency stop
            if (self.vault_path / "Config" / "EMERGENCY_STOP").exists():
                logger.critical("EMERGENCY STOP DETECTED. Shutting down all processes.")
                for name, proc in self.procs.items():
                    proc.terminate()
                sys.exit(0)

            time.sleep(10)

if __name__ == "__main__":
    try:
        HamzWatchdog().run()
    except KeyboardInterrupt:
        logger.info("Watchdog stopped manually.")
