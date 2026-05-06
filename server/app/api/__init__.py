"""Register all API v1 blueprints with the smorest Api."""


def register_blueprints(smorest_api):
    from app.api.v1.admin import blp as admin_blp
    from app.api.v1.appointments import blp as appointments_blp
    from app.api.v1.auth import blp as auth_blp
    from app.api.v1.beds import blp as beds_blp
    from app.api.v1.billing import blp as billing_blp
    from app.api.v1.config_routes import blp as config_blp
    from app.api.v1.consultations import blp as consultations_blp
    from app.api.v1.doctors import blp as doctors_blp
    from app.api.v1.health import blp as health_blp
    from app.api.v1.labs import blp as labs_blp
    from app.api.v1.patients import blp as patients_blp
    from app.api.v1.prescriptions import blp as prescriptions_blp
    from app.api.v1.superadmin import blp as superadmin_blp
    from app.api.v1.superadmin_demo import blp as superadmin_demo_blp
    from app.api.v1.superadmin_fl import (
        disease_tags_blp,
        superadmin_fl_blp,
    )
    from app.api.v1.triage import blp as triage_blp
    from app.api.v1.clinical import blp as clinical_blp

    smorest_api.register_blueprint(health_blp, url_prefix="/api/v1")
    smorest_api.register_blueprint(config_blp, url_prefix="/api/v1/config")
    smorest_api.register_blueprint(auth_blp, url_prefix="/api/v1/auth")
    smorest_api.register_blueprint(patients_blp, url_prefix="/api/v1/patients")
    smorest_api.register_blueprint(doctors_blp, url_prefix="/api/v1/doctors")
    smorest_api.register_blueprint(appointments_blp, url_prefix="/api/v1/appointments")
    smorest_api.register_blueprint(consultations_blp, url_prefix="/api/v1/consultations")
    smorest_api.register_blueprint(prescriptions_blp, url_prefix="/api/v1/prescriptions")
    smorest_api.register_blueprint(labs_blp, url_prefix="/api/v1/labs")
    smorest_api.register_blueprint(billing_blp, url_prefix="/api/v1/billing")
    smorest_api.register_blueprint(beds_blp, url_prefix="/api/v1/beds")
    smorest_api.register_blueprint(admin_blp, url_prefix="/api/v1/admin")
    smorest_api.register_blueprint(superadmin_blp, url_prefix="/api/v1/superadmin")
    smorest_api.register_blueprint(superadmin_fl_blp, url_prefix="/api/v1/superadmin")
    smorest_api.register_blueprint(
        superadmin_demo_blp, url_prefix="/api/v1/superadmin/demo"
    )
    smorest_api.register_blueprint(disease_tags_blp, url_prefix="/api/v1/disease-tags")
    smorest_api.register_blueprint(triage_blp, url_prefix="/api/v1/triage")
    smorest_api.register_blueprint(clinical_blp, url_prefix="/api/v1/clinical")
