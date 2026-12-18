-- Test générique maison : échoue si une valeur est nulle ou négative
{% test strictement_positif(model, column_name) %}
select * from {{ model }} where {{ column_name }} <= 0
{% endtest %}
