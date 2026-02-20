# Bronze to Silver Tier Migration Guide

This document outlines the migration process from Bronze to Silver tier for the Atlas Digital FTE.

## Migration Summary

- **Previous Tier**: Bronze (File System only, simulated actions)
- **New Tier**: Silver (Multi-source, MCP integration, HITL approval)
- **Migration Type**: Enhancement with new capabilities
- **Downtime Required**: Minimal (configuration update only)

## New Folder Structure Created

### Domain-Specific Folders
- `Needs_Action/Personal/` - Personal domain action items
- `Needs_Action/Business/` - Business domain action items
- `Needs_Action/General/` - Items requiring manual classification

### Approval Workflow Folders
- `Pending_Approval/Email/` - Email drafts awaiting approval
- `Pending_Approval/LinkedIn/` - LinkedIn content awaiting approval
- `Approved/Email/` - Approved emails ready for execution
- `Approved/LinkedIn/` - Approved LinkedIn content ready for execution

### Configuration Folders
- `Config/MCP_Servers/` - MCP server configurations
- `Scripts/` - Helper scripts for Silver tier

## Configuration Files Added

### `Config/mcp.json`
Configuration for Model Context Protocol servers to handle external actions.

### `Config/watchers.yaml`
Configuration for multi-source watchers (Gmail, WhatsApp, LinkedIn, File System).

### `Config/orchestrator.yaml`
Enhanced orchestrator configuration for Silver tier features.

## Skills Added

### Skill 05: EmailManagement
Enables email drafting and sending via MCP server with approval workflow.

### Skill 06: LinkedInAutomation
Enables LinkedIn content generation and scheduling with approval workflow.

### Skill 07: DomainClassification
Automatically classifies items as Personal, Business, or General domain.

## Updated Files

### Dashboard.md
Updated to Silver tier with multi-source monitoring status.

### Company_Handbook.md
Enhanced with Silver tier safety rules and procedures.

### config.json
Updated to reflect Silver tier settings and capabilities.

## Backward Compatibility

- All Bronze tier functionality preserved
- File System watcher continues to operate
- Existing folder structure maintained
- Dashboard updates enhanced but compatible
- Skills 1-4 continue to work as before

## Migration Steps Completed

1. ✅ Created new folder structure
2. ✅ Added configuration files
3. ✅ Created new skill files
4. ✅ Updated dashboard and handbook
5. ✅ Added helper scripts
6. ✅ Updated main configuration
7. ✅ Created migration documentation
8. ✅ Validated folder structure

## Post-Migration Verification

1. Verify new folders exist and are writable
2. Test configuration files for syntax errors
3. Confirm all skills are properly formatted
4. Validate dashboard updates properly
5. Check that orchestrator can read new configuration
6. Verify MCP servers can be started with new config
7. Confirm approval workflow functions properly

## Rollback Plan

If migration issues occur:

1. Restore config.json to previous state
2. Temporarily disable new watchers in `watchers.yaml`
3. Continue with Bronze tier functionality using existing components
4. Refer to `README_BRONZE.md` for Bronze tier operation

## Next Steps

1. Configure MCP servers with appropriate credentials
2. Test approval workflows with sample actions
3. Configure rate limits and safety parameters
4. Monitor system performance and classification accuracy
5. Update `Company_Handbook.md` with specific business rules