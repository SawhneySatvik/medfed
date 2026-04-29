"""TrainingJob schemas — request validation + response serialisation."""

from marshmallow import Schema, fields, validate


class TrainingJobCreateSchema(Schema):
    disease_tag_id = fields.Integer(required=True)
    strategy = fields.String(
        load_default="fedavg",
        validate=validate.OneOf(["fedavg", "fedprox"]),
    )
    num_rounds = fields.Integer(load_default=5, validate=validate.Range(min=1, max=50))
    local_epochs = fields.Integer(
        load_default=2, validate=validate.Range(min=1, max=20)
    )
    learning_rate = fields.Float(
        load_default=1e-3, validate=validate.Range(min=1e-6, max=1.0)
    )
    batch_size = fields.Integer(
        load_default=16, validate=validate.Range(min=1, max=256)
    )
    fedprox_mu = fields.Float(
        required=False, validate=validate.Range(min=0.0, max=1.0)
    )
    dp_enabled = fields.Boolean(load_default=False)
    dp_noise_multiplier = fields.Float(
        required=False, validate=validate.Range(min=0.0, max=10.0)
    )
    min_clients = fields.Integer(
        load_default=2, validate=validate.Range(min=1, max=20)
    )
    min_patients_per_client = fields.Integer(
        load_default=5, validate=validate.Range(min=1, max=200)
    )
    auto_apply = fields.Boolean(load_default=False)


class TrainingJobListQuerySchema(Schema):
    status = fields.String(
        required=False,
        validate=validate.OneOf(
            ["pending", "running", "aggregating", "completed", "failed", "cancelled"]
        ),
    )
    disease_tag_id = fields.Integer(required=False)
    page = fields.Integer(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))


class TrainingJobSchema(Schema):
    id = fields.Integer(dump_only=True)
    disease_tag_id = fields.Integer()
    triggered_by_user_id = fields.Integer()
    status = fields.String()
    strategy = fields.String()
    num_rounds = fields.Integer()
    local_epochs = fields.Integer()
    learning_rate = fields.Float()
    batch_size = fields.Integer()
    fedprox_mu = fields.Float()
    dp_enabled = fields.Boolean()
    dp_noise_multiplier = fields.Float()
    min_clients = fields.Integer()
    min_patients_per_client = fields.Integer()
    auto_apply = fields.Boolean()
    cohort_snapshot = fields.Dict()
    metrics = fields.Dict()
    model_version = fields.String()
    model_path = fields.String()
    error_message = fields.String()
    started_at = fields.DateTime()
    completed_at = fields.DateTime()
    created_at = fields.DateTime()
    updated_at = fields.DateTime()
    # Convenience for the UI
    disease_tag_slug = fields.Method("_tag_slug", dump_only=True)
    disease_tag_display_name = fields.Method("_tag_name", dump_only=True)

    def _tag_slug(self, obj):
        tag = getattr(obj, "disease_tag", None)
        return tag.slug if tag else None

    def _tag_name(self, obj):
        tag = getattr(obj, "disease_tag", None)
        return tag.display_name if tag else None


class TrainingJobListSchema(Schema):
    items = fields.List(fields.Nested(TrainingJobSchema))
    total = fields.Integer()
    page = fields.Integer()
    per_page = fields.Integer()
    pages = fields.Integer()


class FLClientRoundSchema(Schema):
    id = fields.Integer(dump_only=True)
    training_job_id = fields.Integer()
    hospital_id = fields.Integer()
    round_num = fields.Integer()
    num_examples = fields.Integer()
    train_loss = fields.Float()
    val_loss = fields.Float()
    val_accuracy = fields.Float()
    val_f1_macro = fields.Float()
    dp_epsilon = fields.Float()
    created_at = fields.DateTime()


class FLClientRoundListSchema(Schema):
    items = fields.List(fields.Nested(FLClientRoundSchema))


class TrainingJobApplyResponseSchema(Schema):
    flags_written = fields.Integer()
    flags_deactivated = fields.Integer()
    by_severity = fields.Dict(keys=fields.String(), values=fields.Integer())
    model_version = fields.String()
