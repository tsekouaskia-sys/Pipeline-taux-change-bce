-- Alerte si la dernière ingestion a mis des lignes de côté : à analyser dans raw.rejets_ingestion
{{ config(severity = 'warn') }}
select *
from {{ source('raw', 'rejets_ingestion') }}
where execution_id = (select max(execution_id) from {{ source('raw', 'journal_executions') }})
