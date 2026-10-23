"""Vienreizēja migrācija: data/sludinajumi.db (vecā struktūra) -> data/sludinajumi_v2.db"""
from sludinajumi.storage.migrate import migrate

sludinajumi, vaksanas = migrate("data/sludinajumi.db", "data/sludinajumi_v2.db")
print(f"Pārnesti {sludinajumi} sludinājumi un {vaksanas} vākšanas reizes")