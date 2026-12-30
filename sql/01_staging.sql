-- Load the raw files as text. Nothing is changed or dropped here, so every problem stays visible.
CREATE SCHEMA IF NOT EXISTS staging;

CREATE OR REPLACE TABLE staging.loans     AS SELECT * FROM read_csv('{raw}/loans.csv',     all_varchar = true);
CREATE OR REPLACE TABLE staging.events    AS SELECT * FROM read_csv('{raw}/events.csv',    all_varchar = true);
CREATE OR REPLACE TABLE staging.countries AS SELECT * FROM read_csv('{raw}/countries.csv', all_varchar = true);
