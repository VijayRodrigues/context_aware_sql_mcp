from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy
from src.privacy.protection import protect_rows, restore_response

def test_pseudonyms_are_consistent_and_restorable():
    mappings, policy = PseudonymMappings(), PrivacyPolicy()
    rows = protect_rows([{'Name': 'John Smith', 'Email': 'john@example.com', 'Phone': '9876543210', 'Amount': 100}], policy, mappings)
    assert rows[0]['Email'].startswith('Customer_')
    assert rows[0]['Phone'] == '[REDACTED]'
    assert 'John Smith' not in str(rows)
    assert 'John Smith' in restore_response('Customer_1 has the highest amount.', policy, mappings)

def test_restoration_can_be_disabled():
    mappings, policy = PseudonymMappings(), PrivacyPolicy(allow_restoration=False)
    rows = protect_rows([{'Name': 'Jane Doe'}], policy, mappings)
    assert restore_response(rows[0]['Name'], policy, mappings) == rows[0]['Name']
