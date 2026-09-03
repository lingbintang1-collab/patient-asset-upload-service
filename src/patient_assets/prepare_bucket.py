import os

from .infrai_storage import InfraiStorage


def main() -> None:
    bucket = os.environ.get("PATIENT_ASSET_BUCKET", "patient-appointment-assets")
    InfraiStorage().create_bucket(bucket)
    print(f"Patient asset bucket is ready: {bucket}")
