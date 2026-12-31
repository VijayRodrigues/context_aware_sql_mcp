"""Generate the complete local synthetic dataset."""
from config import load_settings
from src.database.schema import discover_schema
from src.synthetic.generator import SyntheticGenerator
from src.synthetic.storage import load_metadata


if __name__ == "__main__":
    settings = load_settings()
    schema = discover_schema(settings)
    output = settings.__dict__.get("synthetic_data_dir", "data/synthetic")
    SyntheticGenerator(settings, schema).generate(output)
    print(f"Synthetic dataset written to {output}")
    print(load_metadata(output))
