---
name: vault-architect
description: Design, validate, and evolve Obsidian vault folder structures, naming conventions, and file organization patterns for Digital FTE implementations across Bronze, Silver, Gold, and Platinum tiers. Use when creating or modifying file system architectures for autonomous agent workflows, designing tier-appropriate folder hierarchies, creating naming conventions, designing markdown templates, or planning migration pathways between tiers.
---

# Vault Architect

Design, validate, and evolve Obsidian vault folder structures, naming conventions, and file organization patterns for Digital FTE implementations across Bronze, Silver, Gold, and Platinum tiers.

## When to Use This Skill

Use this skill when you need to:
- Design tier-appropriate folder hierarchies (Bronze/Silver/Gold/Platinum)
- Create domain-separated structures (Personal/Business/General)
- Design state-based folders (Needs_Action, In_Progress, Pending_Approval, Done, Rejected)
- Create consistent file naming conventions and templates
- Plan migration pathways between implementation tiers
- Design specialized folders (Logs, Config, Skills, Scripts, Backups)

## Core Capabilities

### 1. Folder Structure Design
- Design tier-appropriate folder hierarchies (Bronze/Silver/Gold/Platinum)
- Create domain-separated structures (Personal/Business/General)
- Implement state-based folders (Needs_Action, In_Progress, Pending_Approval, Done, Rejected)
- Design specialized folders (Logs, Config, Skills, Scripts, Backups)

### 2. Naming Convention Systems
- Create consistent file naming patterns: `TYPE_TIMESTAMP_ID.md`
- Design semantic prefixes: `EMAIL_`, `PLAN_`, `APPROVAL_`, `LOG_`
- Implement versioning for evolving files
- Create human-readable and machine-parseable names

### 3. Markdown Template Design
- Design YAML frontmatter schemas for each file type
- Create body templates with structured sections
- Implement cross-reference patterns between files
- Design status tracking within files

### 4. Migration Pathways
- Design Bronze → Silver → Gold → Platinum upgrade paths
- Create backward compatibility layers
- Design data migration scripts
- Preserve audit trails during upgrades

## Design Principles

- **Local-First**: All data stays in vault, no external dependencies
- **Agent-Readable**: Structure optimized for both human and AI parsing
- **Git-Friendly**: Works with version control (no binary files, clear diffs)
- **Tier-Scalable**: Easy to extend for higher tiers

## Output Format

When using this skill, always deliver:
1. **Folder Structure Diagram** (ASCII tree)
2. **File Naming Convention** (regex patterns + examples)
3. **Template Files** (YAML frontmatter + markdown body)
4. **Migration Script** (if upgrading from previous tier)
5. **Validation Checklist** (how to verify structure)

## Example Usage Patterns

### Example 1: Design Bronze Tier Structure
**Input:** "Create Bronze tier vault structure for file-processing only"
**Output:** Complete folder structure with templates for Dashboard, Company_Handbook, and basic workflow folders

### Example 2: Upgrade to Silver
**Input:** "Upgrade existing Bronze vault to Silver tier with email and LinkedIn support"
**Output:** Migration script, new folders (Pending_Approval with subfolders), updated templates, backward compatibility notes

### Example 3: Design Git Sync Structure
**Input:** "Design Platinum tier cloud-local sync structure with conflict resolution"
**Output:** Dual-zone architecture, sync folders, claim-by-move rules, single-writer patterns

## Constraints

- Never design structures deeper than 3 levels (hard to navigate)
- Always include a README in root explaining structure
- Use numbered prefixes (00_, 01_) for forced sort order
- Keep file names under 100 characters
- Design for case-insensitive file systems

## Best Practices

### For Tier Design:
- Start with the minimum viable structure for the current tier
- Plan for future expansion without requiring major reorganization
- Maintain backward compatibility when possible
- Document migration paths clearly

### For Naming Conventions:
- Use consistent timestamp formats: YYYYMMDD_HHMMSS
- Include semantic prefixes that indicate file type and purpose
- Maintain human readability while enabling machine parsing
- Use underscores for separation, avoid spaces and special characters

### For Templates:
- Include essential YAML frontmatter for status tracking
- Create clear section headers for consistent organization
- Design cross-reference patterns for related files
- Include examples of proper usage within templates

## Validation Checklist

When designing a vault structure, verify:
- [ ] Structure supports current tier requirements
- [ ] Folder names are clear and unambiguous
- [ ] Naming conventions are consistent across all files
- [ ] Templates include proper YAML frontmatter
- [ ] Migration path is clearly documented if applicable
- [ ] Structure is Git-friendly with clear diff capabilities
- [ ] Maximum depth is not exceeded (3 levels)
- [ ] File names are compatible with different operating systems