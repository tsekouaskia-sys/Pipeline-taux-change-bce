-- La BCE ne publie pas de taux le week-end : une date de samedi ou dimanche signale une anomalie
select *
from {{ ref('stg_taux_change') }}
where extract(isodow from date_taux) in (6, 7)
