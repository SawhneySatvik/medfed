"""
Import all models here so that Alembic/Flask-Migrate can discover them.
"""

from app.models.admission import Admission  # noqa: F401
from app.models.appointment import Appointment  # noqa: F401
from app.models.bed import Bed  # noqa: F401
from app.models.consultation import Consultation  # noqa: F401
from app.models.demo_run import DemoRun, DemoRunRound  # noqa: F401
from app.models.disease_tag import DiseaseTag  # noqa: F401
from app.models.doctor import Doctor, DoctorSchedule  # noqa: F401
from app.models.drug_interaction_rule import DrugInteractionRule  # noqa: F401
from app.models.fl_client_round import FLClientRound  # noqa: F401
from app.models.hospital import Hospital  # noqa: F401
from app.models.invoice import Invoice  # noqa: F401
from app.models.lab_order import LabOrder  # noqa: F401
from app.models.patient import Patient  # noqa: F401
from app.models.patient_tag import PatientTag  # noqa: F401
from app.models.prescription import Prescription, PrescriptionItem  # noqa: F401
from app.models.risk_flag import RiskFlag  # noqa: F401
from app.models.training_job import TrainingJob  # noqa: F401
from app.models.triage_conversation import TriageConversation  # noqa: F401
from app.models.user import User  # noqa: F401
