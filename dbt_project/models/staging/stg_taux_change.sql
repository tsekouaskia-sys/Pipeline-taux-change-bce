-- Couche staging : nettoyage et typage, une ligne par devise et par jour
select
    upper(trim(devise))          as devise,
    date_taux::date              as date_taux,
    taux::numeric(18, 6)         as taux_eur_vers_devise,   -- 1 EUR = x devise
    round(1 / taux, 6)           as taux_devise_vers_eur,   -- 1 devise = x EUR
    ingere_le
from {{ source('raw', 'taux_change') }}
