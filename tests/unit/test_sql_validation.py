from src.sql.validator import validate_sql


def test_valid_select():
    assert validate_sql('SELECT TOP 5 * FROM dbo.Customer', {'Customer'})[0]


def test_rejects_mutation_and_multiple_statements():
    assert not validate_sql('DELETE FROM Customer', {'Customer'})[0]
    assert not validate_sql('SELECT 1; SELECT 2', {'Customer'})[0]


def test_rejects_unknown_table():
    assert not validate_sql('SELECT * FROM SecretTable', {'Customer'})[0]
