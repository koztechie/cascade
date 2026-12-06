// Scoped required-field assessment for one SKU.
// Consumers: report.sh and the blast_radius MCP tool.
// This checks current product state, not the effect of a proposed change.
// A clean result covers stored rules only; it cannot prove graph completeness,
// real-world feed eligibility, sync state, or absence of other risks.
OPTIONAL MATCH (p:Product {sku: $sku})
OPTIONAL MATCH (p)-[:IN_CATEGORY]->(c:Category)
OPTIONAL MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WITH p,
     count(DISTINCT c) AS category_count,
     count(DISTINCT CASE
       WHEN m.required THEN c
     END) AS categories_with_required_rule,
     count(DISTINCT CASE
       WHEN m.required AND m.target_field IS NOT NULL AND m.target_field <> ''
         THEN m
       END) AS required_mappings_checked,
     count(DISTINCT CASE
       WHEN m IS NOT NULL AND
            (m.required IS NULL OR
             (m.required AND (m.target_field IS NULL OR m.target_field = '')))
         THEN m
       END) AS incomplete_mappings,
     count(DISTINCT CASE
       WHEN m.required AND m.target_field IS NOT NULL AND m.target_field <> ''
            AND p[m.target_field] IS NULL
         THEN m
     END) AS missing_fields
RETURN
  CASE
    WHEN p IS NULL THEN 'NO_DATA'
    WHEN p.status IS NULL OR
         (p.status <> 'active' AND p.status <> 'pending')
      THEN 'NOT_ASSESSED'
    WHEN category_count = 0 THEN 'MISSING_LINK'
    WHEN categories_with_required_rule <> category_count
         OR incomplete_mappings > 0
      THEN 'NOT_ASSESSED'
    WHEN missing_fields > 0 THEN 'MODELED_RISK'
    ELSE 'CLEAR_WITHIN_MODEL'
  END AS assessment_status,
  CASE
    WHEN p IS NULL
      THEN 'No Product node matches this SKU in the current graph.'
    WHEN p.status IS NULL OR
         (p.status <> 'active' AND p.status <> 'pending')
      THEN 'Only active and pending products are in the modeled risk scope.'
    WHEN category_count = 0
      THEN 'The Product has no IN_CATEGORY relationship, so no category rules can be assessed.'
    WHEN categories_with_required_rule <> category_count
         AND incomplete_mappings > 0
      THEN 'At least one linked category has no required-field mapping path, and at least one mapping is incomplete; the assessment is incomplete.'
    WHEN categories_with_required_rule <> category_count
      THEN 'At least one linked category has no required-field mapping path; the assessment is incomplete.'
    WHEN incomplete_mappings > 0
      THEN 'At least one mapping has an unknown required flag or a required mapping has no usable target_field; the assessment is incomplete.'
    WHEN missing_fields > 0
      THEN 'At least one applicable stored required-field mapping has a missing target field.'
    ELSE
      'Every linked category has a complete stored required-field rule, and all stored required targets are present. This does not prove graph completeness or external safety.'
  END AS reason,
  category_count,
  categories_with_required_rule,
  required_mappings_checked,
  incomplete_mappings,
  missing_fields
ORDER BY assessment_status;
