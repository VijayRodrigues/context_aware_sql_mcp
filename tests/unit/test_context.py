import pandas as pd
from src.context.builder import ContextBuilder
from src.database.schema import DatabaseSchema, TableInfo, ColumnInfo, ForeignKeyInfo


def test_context_selects_relevant_table_and_relationships(tmp_path):
    (tmp_path / "Customer.parquet").write_bytes(b"") if False else None
    import pyarrow as pa, pyarrow.parquet as pq
    pq.write_table(pa.Table.from_pandas(pd.DataFrame({'CustomerID':[1], 'Name':['Synthetic']})), tmp_path / 'Customer.parquet')
    pq.write_table(pa.Table.from_pandas(pd.DataFrame({'LoanID':[1], 'CustomerID':[1]})), tmp_path / 'Loan.parquet')
    schema = DatabaseSchema([TableInfo('dbo','Customer',[ColumnInfo('CustomerID','int',False,1),ColumnInfo('Name','varchar',True,2)],['CustomerID']), TableInfo('dbo','Loan',[ColumnInfo('LoanID','int',False,1),ColumnInfo('CustomerID','int',False,2)],['LoanID'])], [ForeignKeyInfo('fk','dbo','Loan','CustomerID','dbo','Customer','CustomerID')], [])
    result = ContextBuilder(schema, tmp_path).build('show customer loans')
    assert [t['name'] for t in result['tables']] == ['Customer', 'Loan']
    assert result['tables'][0]['row_count'] == 1
