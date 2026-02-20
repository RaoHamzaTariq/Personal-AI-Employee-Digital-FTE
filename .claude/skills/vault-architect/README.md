# Vault Architect Skill

This skill provides comprehensive tools for designing, validating, and evolving Obsidian vault folder structures for Digital FTE implementations across all tiers (Bronze, Silver, Gold, Platinum).

## Overview

The Vault Architect skill helps create organized, scalable, and semantically meaningful vault architectures that support autonomous agent workflows. It provides:

- Tier-appropriate folder hierarchies
- Consistent naming conventions
- Standardized templates
- Migration pathways between tiers
- Validation tools

## Key Capabilities

1. **Folder Structure Design** - Create appropriate folder hierarchies for each tier
2. **Naming Convention Systems** - Implement consistent file naming patterns
3. **Markdown Template Design** - Provide standardized templates with YAML frontmatter
4. **Migration Pathways** - Plan upgrades between implementation tiers

## Usage Examples

### Creating a new vault structure:
```bash
./scripts/create_vault_structure.sh silver ./my-vault
```

### Validating an existing structure:
```bash
./scripts/validate_vault_structure.sh ./my-vault
```

### Creating template files:
```bash
python3 ./scripts/vault_file_processor.py create --path ./my-vault/01_Needs_Action --type email
```

### Scanning for issues:
```bash
python3 ./scripts/vault_file_processor.py scan --path ./my-vault
```

## Reference Materials

- `references/tier-migration.md` - Details on upgrading between tiers
- `references/naming-templates.md` - Naming conventions and YAML templates
- `references/dashboard-templates.md` - Dashboard templates for different tiers