-- Test générique maison : échoue si la combinaison de colonnes n'est pas unique
{% test unicite_combinee(model, colonnes) %}
select {{ colonnes | join(', ') }}, count(*) as nb
from {{ model }}
group by {{ colonnes | join(', ') }}
having count(*) > 1
{% endtest %}
