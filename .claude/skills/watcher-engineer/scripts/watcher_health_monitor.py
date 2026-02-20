#!/usr/bin/env python3
"""
watcher_health_monitor.py

Monitors the health of running watchers and provides status information.
Can be used standalone or integrated into dashboards.
"""

import json
import time
import psutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

from config_manager import ConfigManager


class WatcherHealthMonitor:
    """Monitors the health of running watchers"""

    def __init__(self, config_path: str = "./Config/watchers.yaml"):
        self.config_manager = ConfigManager(config_path)
        self.config = self.config_manager.config
        self.logger = self._setup_logger()
        self.status_file = Path("Logs/watcher_status.json")

    def _setup_logger(self):
        """Setup logging system"""
        logger = logging.getLogger("WatcherHealthMonitor")
        logger.setLevel(logging.INFO)

        # Console handler
        console_handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        console_handler.setFormatter(formatter)

        logger.addHandler(console_handler)
        return logger

    def get_watcher_processes(self) -> List[psutil.Process]:
        """Find running watcher processes"""
        watcher_processes = []

        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time']):
            try:
                # Look for processes that might be watcher processes
                cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else proc.info['name']

                if ('python' in cmdline.lower() and
                    any(watcher in cmdline.lower() for watcher in ['watcher', 'orchestrator'])):
                    watcher_processes.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        return watcher_processes

    def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health metrics"""
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "memory_available_mb": psutil.virtual_memory().available / (1024 * 1024),
            "disk_percent": psutil.disk_usage('/').percent,
            "disk_free_gb": psutil.disk_usage('/').free / (1024**3),
            "uptime_seconds": time.time() - psutil.boot_time(),
            "process_count": len(psutil.pids()),
            "network_io": {
                "bytes_sent": psutil.net_io_counters().bytes_sent,
                "bytes_recv": psutil.net_io_counters().bytes_recv
            }
        }

    def get_watcher_health(self) -> List[Dict[str, Any]]:
        """Get health status of running watchers"""
        watcher_processes = self.get_watcher_processes()
        watcher_health = []

        for proc in watcher_processes:
            try:
                proc_info = {
                    "pid": proc.pid,
                    "name": proc.name(),
                    "status": proc.status(),
                    "cpu_percent": proc.cpu_percent(),
                    "memory_mb": proc.memory_info().rss / (1024 * 1024),
                    "create_time": datetime.fromtimestamp(proc.create_time()).isoformat(),
                    "cmdline": ' '.join(proc.cmdline()) if proc.cmdline() else '',
                    "num_threads": proc.num_threads()
                }
                watcher_health.append(proc_info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        return watcher_health

    def check_watcher_files(self) -> Dict[str, Any]:
        """Check for watcher-related files and their status"""
        status = {
            "last_run_logs": [],
            "state_files": [],
            "config_status": {}
        }

        # Look for log files
        logs_dir = Path("Logs")
        if logs_dir.exists():
            for log_file in logs_dir.glob("watcher_*.log"):
                creation_time = datetime.fromtimestamp(log_file.stat().st_ctime)
                modification_time = datetime.fromtimestamp(log_file.stat().st_mtime)

                # Get last few lines of log file
                try:
                    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        recent_lines = lines[-5:] if len(lines) >= 5 else lines
                except:
                    recent_lines = []

                status["last_run_logs"].append({
                    "name": log_file.name,
                    "size_kb": log_file.stat().st_size / 1024,
                    "created": creation_time.isoformat(),
                    "modified": modification_time.isoformat(),
                    "recent_lines": [line.strip() for line in recent_lines]
                })

        # Look for state files
        for state_file in Path(".").rglob("state_*.json"):
            modification_time = datetime.fromtimestamp(state_file.stat().st_mtime)
            status["state_files"].append({
                "name": state_file.name,
                "path": str(state_file.absolute()),
                "size_bytes": state_file.stat().st_size,
                "modified": modification_time.isoformat()
            })

        # Check config file status
        config_path = Path(self.config_manager.config_path)
        if config_path.exists():
            config_time = datetime.fromtimestamp(config_path.stat().st_mtime)
            status["config_status"] = {
                "exists": True,
                "modified": config_time.isoformat(),
                "size_bytes": config_path.stat().st_size
            }
        else:
            status["config_status"] = {"exists": False}

        return status

    def generate_health_report(self) -> Dict[str, Any]:
        """Generate a comprehensive health report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "system_health": self.get_system_health(),
            "watcher_health": self.get_watcher_health(),
            "watcher_files": self.check_watcher_files(),
            "config_watchers_enabled": {
                name: self.config_manager.is_watcher_enabled(name)
                for name in ['filesystem', 'gmail', 'whatsapp', 'linkedin']
            }
        }

        return report

    def save_status(self, report: Dict[str, Any]):
        """Save status report to file"""
        with open(self.status_file, 'w') as f:
            json.dump(report, f, indent=2)

    def print_status(self, report: Dict[str, Any]):
        """Print human-readable status report"""
        print("="*60)
        print("WATCHER HEALTH REPORT")
        print("="*60)
        print(f"Generated: {report['timestamp']}")
        print()

        # System Health
        print("SYSTEM HEALTH:")
        sys_health = report['system_health']
        print(f"  CPU Usage: {sys_health['cpu_percent']:.1f}%")
        print(f"  Memory Usage: {sys_health['memory_percent']:.1f}% "
              f"({sys_health['memory_available_mb']:.1f} MB available)")
        print(f"  Disk Usage: {sys_health['disk_percent']:.1f}% "
              f"({sys_health['disk_free_gb']:.1f} GB free)")
        print()

        # Running Watchers
        print("RUNNING WATCHERS:")
        if report['watcher_health']:
            for watcher in report['watcher_health']:
                print(f"  PID {watcher['pid']}: {watcher['name']} - {watcher['status']}")
                print(f"    CPU: {watcher['cpu_percent']:.1f}%, Memory: {watcher['memory_mb']:.1f} MB")
                print(f"    Started: {watcher['create_time']}")
        else:
            print("  No watcher processes found")
        print()

        # Config Status
        print("CONFIGURED WATCHERS:")
        for name, enabled in report['config_watchers_enabled'].items():
            status_char = "✓" if enabled else "✗"
            print(f"  {status_char} {name.capitalize()}")
        print()

        # Files Status
        print("FILE SYSTEM STATUS:")
        files = report['watcher_files']
        print(f"  Log files: {len(files['last_run_logs'])}")
        print(f"  State files: {len(files['state_files'])}")
        print(f"  Config file: {'✓ Found' if files['config_status']['exists'] else '✗ Missing'}")
        print()

        # Recent Logs
        if files['last_run_logs']:
            print("MOST RECENT LOG ENTRIES:")
            for log in files['last_run_logs']:
                print(f"  {log['name']} - Recent entries:")
                for line in log.get('recent_lines', [])[-3:]:  # Last 3 lines
                    print(f"    {line}")
                print()

    def monitor_loop(self, interval: int = 60):
        """Run monitoring loop"""
        print(f"Starting health monitor (checking every {interval}s). Press Ctrl+C to stop.")

        try:
            while True:
                report = self.generate_health_report()
                self.save_status(report)

                # Clear screen and print fresh report
                import os
                os.system('clear' if os.name != 'nt' else 'cls')

                self.print_status(report)

                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nHealth monitoring stopped.")
        except Exception as e:
            self.logger.error(f"Error in monitoring loop: {str(e)}")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Watcher Health Monitor')
    parser.add_argument('--config', '-c', default='./Config/watchers.yaml',
                       help='Path to configuration file')
    parser.add_argument('--interval', '-i', type=int, default=60,
                       help='Monitoring interval in seconds')
    parser.add_argument('--once', action='store_true',
                       help='Run once and exit instead of continuous monitoring')

    args = parser.parse_args()

    monitor = WatcherHealthMonitor(args.config)

    if args.once:
        report = monitor.generate_health_report()
        monitor.save_status(report)
        monitor.print_status(report)
    else:
        monitor.monitor_loop(args.interval)


if __name__ == "__main__":
    main()