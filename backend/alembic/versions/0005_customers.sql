CREATE TABLE segment_run (
    dataset_id TEXT NOT NULL,
    id BIGINT NOT NULL,
    revision BIGINT NOT NULL,
    start_date DATE NOT NULL,
    cutoff DATE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    fingerprint TEXT NOT NULL,
    outcome TEXT NOT NULL,
    evidence JSONB NOT NULL,
    CONSTRAINT pk_segment_run PRIMARY KEY (dataset_id, id),
    CONSTRAINT uq_segment_run_dataset_id_id_revision UNIQUE (dataset_id, id, revision),
    CONSTRAINT ck_segment_run_outcome CHECK (outcome IN ('selected', 'abstained', 'failed')),
    CONSTRAINT ck_segment_run_window CHECK (id>0 AND revision>0 AND cutoff-start_date=180),
    CONSTRAINT ck_segment_run_metadata CHECK (jsonb_typeof(evidence)='object' AND fingerprint ~ '^[0-9a-f]{64}$'),
    CONSTRAINT fk_segment_run_dataset_id_dataset FOREIGN KEY(dataset_id) REFERENCES dataset (dataset_id) ON DELETE RESTRICT
);

CREATE TABLE segment_assignment (
    dataset_id TEXT NOT NULL,
    id BIGINT NOT NULL,
    revision BIGINT NOT NULL,
    segment_run_id BIGINT NOT NULL,
    customer_id BIGINT NOT NULL,
    cluster BIGINT NOT NULL,
    days BIGINT NOT NULL,
    orders BIGINT NOT NULL,
    monetary NUMERIC(20, 6) NOT NULL,
    CONSTRAINT pk_segment_assignment PRIMARY KEY (dataset_id, id),
    CONSTRAINT fk_segment_assignment_dataset_id_segment_run FOREIGN KEY(dataset_id, segment_run_id, revision) REFERENCES segment_run (dataset_id, id, revision) ON DELETE RESTRICT,
    CONSTRAINT fk_segment_assignment_dataset_id_customer FOREIGN KEY(dataset_id, customer_id) REFERENCES customer (dataset_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_segment_assignment_dataset_id_segment_run_id_customer_id UNIQUE (dataset_id, segment_run_id, customer_id),
    CONSTRAINT ck_segment_assignment_features CHECK (days BETWEEN 1 AND 180 AND orders>0 AND cluster BETWEEN 0 AND 5),
    CONSTRAINT fk_segment_assignment_dataset_id_dataset FOREIGN KEY(dataset_id) REFERENCES dataset (dataset_id) ON DELETE RESTRICT,
    CONSTRAINT ck_segment_assignment_finite_monetary CHECK (monetary <> 'NaN'::numeric)
);
