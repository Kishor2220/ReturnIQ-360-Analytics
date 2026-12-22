# Report source

Use the PBIP path printed by startup and the [Power BI guide](../../POWERBI_GUIDE.md). The model in [definition/tables](../../ReturnIQ-360.SemanticModel/definition/tables/) defines the actual measures. The DAX examples use the short names Order Items and Return Cases for teaching.

The return case fact includes only active cases. Its excluded_repeats column supplies the Quality card. The scenario selector and summary are disconnected from the item-to-case relationship. The PBIDS file is a template for the default database port.
