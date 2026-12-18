-- Détection d'anomalie : une variation de plus de 5 % en un jour est suspecte pour ces devises
{{ config(severity = 'warn') }}
select *
from {{ ref('fct_taux_change_journalier') }}
where abs(variation_jour_pct) > 5
