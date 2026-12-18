-- Agrégat mensuel prêt pour Power BI : moyenne, extrêmes et volatilité par devise
select
    devise,
    date_trunc('month', date_taux)::date         as mois,
    count(*)                                     as nb_jours_cotes,
    round(avg(taux_eur_vers_devise), 6)          as taux_moyen,
    min(taux_eur_vers_devise)                    as taux_min,
    max(taux_eur_vers_devise)                    as taux_max,
    round(stddev_samp(variation_jour_pct), 4)    as volatilite_pct
from {{ ref('fct_taux_change_journalier') }}
group by devise, date_trunc('month', date_taux)
