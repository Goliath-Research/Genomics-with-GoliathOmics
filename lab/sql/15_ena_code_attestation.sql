-- Official O23 prerequisite for the public ENA import.
-- GoliathOmics refuses patient create/update until the institution has an active
-- omics/InstitutionCodeAttestation. This lab attests only the public ENA institution.
\set ON_ERROR_STOP on

DO $attest$
DECLARE
  v_user int;
  v_inst int;
  v_sha text;
BEGIN
  SELECT "ID" INTO v_user
  FROM "RBAC"."Users"
  WHERE username = 'lab_operator' AND "Active" = 1
  ORDER BY "ID"
  LIMIT 1;
  IF v_user IS NULL THEN
    RAISE EXCEPTION 'lab operator user is missing';
  END IF;

  SELECT "ID" INTO v_inst FROM portal."Institutions" WHERE "Name" = 'ENA';
  IF v_inst IS NULL THEN
    SELECT institution_id INTO v_inst
    FROM omics_clinical.fn_semantic_institution_create(
      v_user,
      '{"name":"ENA"}'::jsonb
    );
  END IF;

  IF omics_clinical.fn_institution_has_active_code_attestation(v_inst) THEN
    RETURN;
  END IF;

  -- SHA-256 of the lab statement that ENA public archive codes are not derived
  -- from direct identifiers. This is a disposable-lab attestation, not a partner DUA.
  v_sha := encode(sha256(convert_to(
    'Academy lab: ENA public archive codes are randomly assigned and not derived from direct identifiers.',
    'UTF8'
  )), 'hex');

  PERFORM omics_clinical.sp_institution_code_attest(
    v_inst,
    v_user,
    'academy-lab-v1',
    true,
    true,
    true,
    now() + interval '180 days',
    v_sha
  );
END
$attest$;
