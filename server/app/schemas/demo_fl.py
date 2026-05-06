"""Marshmallow schemas for the FL demo (Phase 3.6) endpoints."""

from marshmallow import Schema, fields, validate


class DemoPartitionSchema(Schema):
    client_id = fields.Integer()
    label = fields.String()
    n_total = fields.Integer()
    n_train = fields.Integer()
    n_val = fields.Integer()
    n_positive = fields.Integer()
    n_negative = fields.Integer()
    positive_rate = fields.Float()
    age_min = fields.Integer()
    age_max = fields.Integer()
    glucose_mean = fields.Float()


class DemoDatasetSchema(Schema):
    feature_names = fields.List(fields.String())
    total_rows = fields.Integer()
    positive_rate = fields.Float()
    train_size = fields.Integer()
    test_size = fields.Integer()
    num_clients = fields.Integer()
    partition_strategy = fields.String()
    partitions = fields.List(fields.Nested(DemoPartitionSchema))


class DemoConfusionRowSchema(Schema):
    """[[TN, FP], [FN, TP]] — flattened to a list of two 2-int rows."""

    pass  # we serialise as raw nested list via fields.Raw


class DemoBaselineSchema(Schema):
    accuracy = fields.Float()
    f1 = fields.Float()
    precision = fields.Float()
    recall = fields.Float()
    loss = fields.Float()
    confusion = fields.Raw()  # [[tn, fp], [fn, tp]]
    num_epochs = fields.Integer()
    train_size = fields.Integer()
    test_size = fields.Integer()


class DemoRunCreateSchema(Schema):
    strategy = fields.String(
        required=True, validate=validate.OneOf(["fedavg", "fedprox"])
    )
    num_rounds = fields.Integer(load_default=10, validate=validate.Range(min=1, max=30))
    local_epochs = fields.Integer(
        load_default=2, validate=validate.Range(min=1, max=10)
    )
    learning_rate = fields.Float(load_default=0.01)
    batch_size = fields.Integer(
        load_default=16, validate=validate.Range(min=4, max=128)
    )
    fedprox_mu = fields.Float(load_default=0.01)


class DemoFinalMetricsSchema(Schema):
    accuracy = fields.Float()
    f1 = fields.Float()
    precision = fields.Float()
    recall = fields.Float()
    loss = fields.Float()
    confusion = fields.Raw()
    n_test = fields.Integer()


class DemoRunSchema(Schema):
    id = fields.Integer()
    kind = fields.String()
    strategy = fields.String()
    status = fields.String()
    num_rounds = fields.Integer()
    local_epochs = fields.Integer()
    learning_rate = fields.Float()
    batch_size = fields.Integer()
    fedprox_mu = fields.Float(allow_none=True)
    num_clients = fields.Integer()
    seed = fields.Integer()
    partition_strategy = fields.String()
    partition_summary = fields.Raw(allow_none=True)
    final_metrics = fields.Raw(allow_none=True)
    error_message = fields.String(allow_none=True)
    started_at = fields.DateTime(allow_none=True)
    completed_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime()


class DemoRunListSchema(Schema):
    items = fields.List(fields.Nested(DemoRunSchema))
    total = fields.Integer()


class DemoRunRoundSchema(Schema):
    id = fields.Integer()
    demo_run_id = fields.Integer()
    round_num = fields.Integer()
    client_id = fields.Integer()
    num_examples = fields.Integer()
    train_loss = fields.Float(allow_none=True)
    val_loss = fields.Float(allow_none=True)
    val_accuracy = fields.Float(allow_none=True)
    val_f1 = fields.Float(allow_none=True)


class DemoRunRoundListSchema(Schema):
    items = fields.List(fields.Nested(DemoRunRoundSchema))
