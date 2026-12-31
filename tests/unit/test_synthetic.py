import pandas as pd
from src.synthetic.validator import validate_dataset


def test_validator_accepts_matching_rows_and_relationships():
    from src.database.schema import DatabaseSchema, TableInfo, ColumnInfo, ForeignKeyInfo
    schema = DatabaseSchema([TableInfo('dbo','Parent',[ColumnInfo('ID','int',False,1)],['ID']), TableInfo('dbo','Child',[ColumnInfo('ID','int',False,1),ColumnInfo('ParentID','int',False,2)],['ID'])], [ForeignKeyInfo('fk','dbo','Child','ParentID','dbo','Parent','ID')], [])
    frames = {'Parent': pd.DataFrame({'ID':[1]}), 'Child': pd.DataFrame({'ID':[1], 'ParentID':[1]})}
    assert validate_dataset(frames, {'Parent':1,'Child':1}, schema) == []


def test_validator_detects_broken_relationship():
    from src.database.schema import DatabaseSchema, TableInfo, ColumnInfo, ForeignKeyInfo
    schema = DatabaseSchema([TableInfo('dbo','Parent',[ColumnInfo('ID','int',False,1)],['ID']), TableInfo('dbo','Child',[ColumnInfo('ID','int',False,1),ColumnInfo('ParentID','int',False,2)],['ID'])], [ForeignKeyInfo('fk','dbo','Child','ParentID','dbo','Parent','ID')], [])
    frames = {'Parent': pd.DataFrame({'ID':[1]}), 'Child': pd.DataFrame({'ID':[1], 'ParentID':[9]})}
    assert validate_dataset(frames, {'Parent':1,'Child':1}, schema)
