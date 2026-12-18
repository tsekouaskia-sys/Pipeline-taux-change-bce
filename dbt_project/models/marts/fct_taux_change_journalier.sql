-- Table de faits : taux quotidien + variation par rapport au jour de cotation précédent
with taux as (
    select * from {{ ref('stg_taux_change') }}
)

select
    devise,
    date_taux,
    taux_eur_vers_devise,
    taux_devise_vers_eur,
    lag(taux_eur_vers_devise) over (partition by devise order by date_taux) as taux_veille,
    round(
        100 * (taux_eur_vers_devise
               / nullif(lag(taux_eur_vers_devise) over (partition by devise order by date_taux), 0) - 1),
        4
    ) as variation_jour_pct
from taux
