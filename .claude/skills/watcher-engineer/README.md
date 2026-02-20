# Watcher Engineer Skill

This skill provides comprehensive tools for designing and implementing robust, resilient monitoring systems that create "digital senses" to detect changes across files, emails, messages, and APIs without overwhelming the system or hitting rate limits.

## Overview

The Watcher Engineer skill helps create monitoring systems for the Digital FTE that can watch external sources (Gmail, WhatsApp, LinkedIn, File System) and convert detected events into structured action items. The skill emphasizes:

- Event detection patterns (polling, webhooks, push notifications)
- Rate limiting and throttling to respect API limits
- State management to avoid duplicate processing
- Error resilience with circuit breakers
- Multi-source orchestration capabilities

## Key Capabilities

1. **Event Detection Patterns** - Choose from polling, webhook simulation, push notifications, or hybrid approaches
2. **Rate Limiting** - Implement token bucket algorithms and exponential backoff
3. **State Management** - Persist processed item IDs to avoid duplicates
4. **Error Resilience** - Design circuit breakers and health checks
5. **Multi-Source Orchestration** - Coordinate between multiple watchers

## Usage Examples

### Setting up watcher system:
```bash
python setup_watchers.py
```

### Running the orchestrator:
```bash
python Scripts/watcher_orchestrator.py --config Config/watchers.yaml
```

### Monitoring health:
```bash
python Scripts/watcher_health_monitor.py --interval 30
```

## Reference Materials

- `references/implementation-patterns.md` - Detailed implementation patterns for each watcher type
- `references/configuration-safety.md` - Configuration schemas and safety implementations

## Scripts Included

- `setup_watchers.py` - Initialize directory structure and configuration
- `watcher_orchestrator.py` - Main orchestrator for all watchers
- `watcher_health_monitor.py` - Monitor running watchers and system health