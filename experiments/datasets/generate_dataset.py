"""
experiments/datasets/generate_dataset.py — Formal-first 200+ argument benchmark generator.

Construction Order (Zero Contamination / Formal Ground Truth):
    1. Define formal logic AST programmatically.
    2. Verify formal ground truth using Z3 SMT solver.
    3. Generate natural-language realizations.
    4. Validate and export to argument_dataset.json.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Add backend root to path
backend_path = Path(__file__).resolve().parent.parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.services.formalizer.logic_ast import (
    Atom, Not, And, Or, Implies, Iff,
    logic_node_to_str,
)
from app.services.verifier.z3_verifier import verify_argument, VerificationStatus


def generate_benchmark_dataset(output_file: Path) -> int:
    """Generate 200+ controlled logic problems with Z3-verified ground truth."""
    examples = []

    # Domain vocabulary banks
    domains = [
        {"P": ("it rains", "Rain"), "Q": ("the ground is wet", "WetGround"), "R": ("the grass grows", "GrassGrows"), "S": ("the lawnmower is used", "LawnmowerUsed")},
        {"P": ("the alarm sounds", "AlarmSounds"), "Q": ("the building evacuates", "Evacuates"), "R": ("the fire department arrives", "FireDeptArrives"), "S": ("the road is closed", "RoadClosed")},
        {"P": ("the power goes out", "PowerOut"), "Q": ("the lights turn off", "LightsOff"), "R": ("the generator starts", "GeneratorStarts"), "S": ("the battery charges", "BatteryCharges")},
        {"P": ("Alice studies hard", "AliceStudies"), "Q": ("Alice passes the exam", "AlicePasses"), "R": ("Alice graduates", "AliceGraduates"), "S": ("Alice gets hired", "AliceHired")},
        {"P": ("the price drops", "PriceDrops"), "Q": ("demand increases", "DemandIncreases"), "R": ("production ramps up", "ProductionRamps"), "S": ("inventory clears", "InventoryClears")},
        {"P": ("the temperature drops below zero", "Freezing"), "Q": ("the lake freezes over", "LakeFreezes"), "R": ("people go ice skating", "IceSkating"), "S": ("winter festival begins", "FestivalBegins")},
        {"P": ("the code compiles cleanly", "CodeCompiles"), "Q": ("the automated tests pass", "TestsPass"), "R": ("the software deploys to production", "DeploysToProd"), "S": ("users receive the update", "UsersGetUpdate")},
        {"P": ("the patient takes the medication", "TakesMed"), "Q": ("the infection clears", "InfectionClears"), "R": ("the patient recovers fully", "PatientRecovers"), "S": ("the patient is discharged", "Discharged")},
        {"P": ("the soil is rich in nitrogen", "SoilNitrogen"), "Q": ("the crops yield heavily", "HeavyYield"), "R": ("the farm turns a profit", "FarmProfit"), "S": ("the farmers reinvest", "Reinvest")},
        {"P": ("the engine overheats", "EngineOverheats"), "Q": ("the warning light blinks", "WarningLight"), "R": ("the car pulls over", "PullsOver"), "S": ("the mechanic inspects it", "MechanicInspects")},
        {"P": ("the currency depreciates", "CurrencyDepreciates"), "Q": ("exports become cheaper", "ExportsCheaper"), "R": ("foreign sales increase", "SalesIncrease"), "S": ("trade deficit shrinks", "DeficitShrinks")},
        {"P": ("the satellite transmits signal", "SignalSent"), "Q": ("the ground station receives telemetry", "TelemetryReceived"), "R": ("orbit coordinates are confirmed", "OrbitConfirmed"), "S": ("mission proceeds", "MissionProceeds")},
        {"P": ("the security certificate expires", "CertExpires"), "Q": ("the browser shows a warning", "BrowserWarning"), "R": ("users abort the connection", "UsersAbort"), "S": ("traffic plummets", "TrafficPlummets")},
        {"P": ("the vaccine is distributed", "VaccineDistributed"), "Q": ("community immunity increases", "ImmunityIncreases"), "R": ("hospitalizations decline", "HospitalizationsDecline"), "S": ("restrictions are lifted", "RestrictionsLifted")},
        {"P": ("the train arrives on schedule", "TrainOnTime"), "Q": ("commuters reach work on time", "CommutersOnTime"), "R": ("the morning meeting starts promptly", "MeetingStarts"), "S": ("the project deadline is met", "DeadlineMet")},
        {"P": ("the sensor detects motion", "MotionDetected"), "Q": ("the floodlights illuminate", "FloodlightsOn"), "R": ("the camera records footage", "CameraRecords"), "S": ("the security guard checks", "GuardChecks")},
        {"P": ("the company hits revenue target", "HitsRevenue"), "Q": ("employees receive bonuses", "BonusesPaid"), "R": ("job satisfaction improves", "SatisfactionImproves"), "S": ("employee turnover drops", "TurnoverDrops")},
        {"P": ("the chef adds special spices", "AddsSpices"), "Q": ("the sauce tastes aromatic", "SauceAromatic"), "R": ("the patrons leave positive reviews", "PositiveReviews"), "S": ("the restaurant earns a Michelin star", "MichelinStar")},
        {"P": ("the battery reaches full charge", "FullCharge"), "Q": ("the green LED glows solid", "GreenLED"), "R": ("the charging stops automatically", "ChargingStops"), "S": ("the device enters standby", "DeviceStandby")},
        {"P": ("the dam gates open", "DamOpens"), "Q": ("water level in reservoir lowers", "WaterLowers"), "R": ("the downstream flow increases", "DownstreamIncreases"), "S": ("the riverbanks are flooded", "RiverbanksFlooded")},
    ]

    item_id = 1

    # ─────────────────────────────────────────────────────────────────────────
    # 1. Modus Ponens (L1 - Valid) : P → Q, P ⊢ Q
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Implies(antecedent=p_ast, consequent=q_ast)
        prem2_ast = p_ast
        conc_ast = q_ast

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"mp_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. We know that {p_text}. Therefore, {q_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "modus_ponens",
            "difficulty": "L1",
            "premises_text": [f"If {p_text}, then {q_text}.", f"We know that {p_text}."],
            "conclusion_text": f"Therefore, {q_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 2. Modus Tollens (L1 - Valid) : P → Q, ¬Q ⊢ ¬P
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Implies(antecedent=p_ast, consequent=q_ast)
        prem2_ast = Not(operand=q_ast)
        conc_ast = Not(operand=p_ast)

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"mt_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. However, it is not the case that {q_text}. Consequently, it is not the case that {p_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "modus_tollens",
            "difficulty": "L1",
            "premises_text": [f"If {p_text}, then {q_text}.", f"It is not the case that {q_text}."],
            "conclusion_text": f"Consequently, it is not the case that {p_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 3. Affirming the Consequent (L1 - Invalid) : P → Q, Q ⊢ P
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Implies(antecedent=p_ast, consequent=q_ast)
        prem2_ast = q_ast
        conc_ast = p_ast

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.INVALID

        examples.append({
            "id": f"ac_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. It is observed that {q_text}. Thus, it must be that {p_text}.",
            "ground_truth": "INVALID",
            "logic_pattern": "affirming_consequent",
            "difficulty": "L1",
            "premises_text": [f"If {p_text}, then {q_text}.", f"It is observed that {q_text}."],
            "conclusion_text": f"Thus, it must be that {p_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 4. Denying the Antecedent (L1 - Invalid) : P → Q, ¬P ⊢ ¬Q
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Implies(antecedent=p_ast, consequent=q_ast)
        prem2_ast = Not(operand=p_ast)
        conc_ast = Not(operand=q_ast)

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.INVALID

        examples.append({
            "id": f"da_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. It is false that {p_text}. Hence, {q_text} will not occur.",
            "ground_truth": "INVALID",
            "logic_pattern": "denying_antecedent",
            "difficulty": "L1",
            "premises_text": [f"If {p_text}, then {q_text}.", f"It is false that {p_text}."],
            "conclusion_text": f"Hence, {q_text} will not occur.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 5. Hypothetical Syllogism (L2 - Valid) : P → Q, Q → R ⊢ P → R
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        r_text, r_name = d["R"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        r_ast = Atom(name=r_name)
        prem1_ast = Implies(antecedent=p_ast, consequent=q_ast)
        prem2_ast = Implies(antecedent=q_ast, consequent=r_ast)
        conc_ast = Implies(antecedent=p_ast, consequent=r_ast)

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"hs_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. If {q_text}, then {r_text}. Therefore, if {p_text}, then {r_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "hypothetical_syllogism",
            "difficulty": "L2",
            "premises_text": [f"If {p_text}, then {q_text}.", f"If {q_text}, then {r_text}."],
            "conclusion_text": f"Therefore, if {p_text}, then {r_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 6. Disjunctive Syllogism (L2 - Valid) : P ∨ Q, ¬P ⊢ Q
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Or(left=p_ast, right=q_ast)
        prem2_ast = Not(operand=p_ast)
        conc_ast = q_ast

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"ds_{item_id:03d}",
            "argument": f"Either {p_text} or {q_text}. It is clearly established that it is not the case that {p_text}. Hence, {q_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "disjunctive_syllogism",
            "difficulty": "L2",
            "premises_text": [f"Either {p_text} or {q_text}.", f"It is not the case that {p_text}."],
            "conclusion_text": f"Hence, {q_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 7. Disjunctive Fallacy / False Elimination (L2 - Invalid) : P ∨ Q, P ⊢ ¬Q
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Or(left=p_ast, right=q_ast)
        prem2_ast = p_ast
        conc_ast = Not(operand=q_ast)

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.INVALID

        examples.append({
            "id": f"df_{item_id:03d}",
            "argument": f"Either {p_text} or {q_text}. We observe that {p_text}. Therefore, {q_text} cannot be true.",
            "ground_truth": "INVALID",
            "logic_pattern": "affirming_disjunct",
            "difficulty": "L2",
            "premises_text": [f"Either {p_text} or {q_text}.", f"We observe that {p_text}."],
            "conclusion_text": f"Therefore, {q_text} cannot be true.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 8. Biconditional (IFF) Valid & Invalid (L2)
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains[:10]:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1_ast = Iff(left=p_ast, right=q_ast)
        prem2_ast = q_ast
        conc_ast = p_ast

        z3_res = verify_argument([prem1_ast, prem2_ast], conc_ast)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"iff_v_{item_id:03d}",
            "argument": f"{p_text} if and only if {q_text}. We know that {q_text}. Therefore, {p_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "biconditional_modus_ponens",
            "difficulty": "L2",
            "premises_text": [f"{p_text} if and only if {q_text}.", f"We know that {q_text}."],
            "conclusion_text": f"Therefore, {p_text}.",
            "formal_gold": {
                "premises": [prem1_ast.to_dict(), prem2_ast.to_dict()],
                "conclusion": conc_ast.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 9. Complex Multi-Step Chain (L3 - Valid) : P → Q, Q → R, R → S, P ⊢ S
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        r_text, r_name = d["R"]
        s_text, s_name = d["S"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        r_ast = Atom(name=r_name)
        s_ast = Atom(name=s_name)

        prem1 = Implies(antecedent=p_ast, consequent=q_ast)
        prem2 = Implies(antecedent=q_ast, consequent=r_ast)
        prem3 = Implies(antecedent=r_ast, consequent=s_ast)
        prem4 = p_ast
        conc = s_ast

        z3_res = verify_argument([prem1, prem2, prem3, prem4], conc)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"chain_v_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. If {q_text}, then {r_text}. If {r_text}, then {s_text}. Given that {p_text}, it follows that {s_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "multi_step_deduction",
            "difficulty": "L3",
            "premises_text": [
                f"If {p_text}, then {q_text}.",
                f"If {q_text}, then {r_text}.",
                f"If {r_text}, then {s_text}.",
                f"Given that {p_text}.",
            ],
            "conclusion_text": f"It follows that {s_text}.",
            "formal_gold": {
                "premises": [prem1.to_dict(), prem2.to_dict(), prem3.to_dict(), prem4.to_dict()],
                "conclusion": conc.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 10. Multi-Step Broken Chain (L3 - Invalid) : P → Q, Q → R, S, P ⊢ S
    # (Gap in inference)
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        r_text, r_name = d["R"]
        s_text, s_name = d["S"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        r_ast = Atom(name=r_name)
        s_ast = Atom(name=s_name)

        prem1 = Implies(antecedent=p_ast, consequent=q_ast)
        prem2 = Implies(antecedent=q_ast, consequent=r_ast)
        prem3 = p_ast
        conc = s_ast  # S has no connection to R

        z3_res = verify_argument([prem1, prem2, prem3], conc)
        assert z3_res.status == VerificationStatus.INVALID

        examples.append({
            "id": f"chain_inv_{item_id:03d}",
            "argument": f"If {p_text}, then {q_text}. If {q_text}, then {r_text}. We know that {p_text}. Thus, {s_text}.",
            "ground_truth": "INVALID",
            "logic_pattern": "non_sequitur_chain",
            "difficulty": "L3",
            "premises_text": [
                f"If {p_text}, then {q_text}.",
                f"If {q_text}, then {r_text}.",
                f"We know that {p_text}.",
            ],
            "conclusion_text": f"Thus, {s_text}.",
            "formal_gold": {
                "premises": [prem1.to_dict(), prem2.to_dict(), prem3.to_dict()],
                "conclusion": conc.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 11. Complex with Distractor & Nested Disjunctions (L4 - Valid & Invalid)
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        r_text, r_name = d["R"]
        s_text, s_name = d["S"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        r_ast = Atom(name=r_name)
        s_ast = Atom(name=s_name)

        # Valid: (P ∨ Q) → R, P, (S → S distractor) ⊢ R
        prem1 = Implies(antecedent=Or(left=p_ast, right=q_ast), consequent=r_ast)
        prem2 = p_ast
        prem3 = Implies(antecedent=s_ast, consequent=s_ast)
        conc = r_ast

        z3_res = verify_argument([prem1, prem2, prem3], conc)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"distractor_v_{item_id:03d}",
            "argument": f"If either {p_text} or {q_text}, then {r_text}. In addition, if {s_text} then {s_text}. Fact: {p_text}. Therefore, {r_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "nested_disjunctive_implication",
            "difficulty": "L4",
            "premises_text": [
                f"If either {p_text} or {q_text}, then {r_text}.",
                f"If {s_text} then {s_text}.",
                f"{p_text}.",
            ],
            "conclusion_text": f"Therefore, {r_text}.",
            "formal_gold": {
                "premises": [prem1.to_dict(), prem2.to_dict(), prem3.to_dict()],
                "conclusion": conc.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 12. Contradictory Premises (L2 - Invalid / Contradictory)
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains[:10]:
        p_text, p_name = d["P"]
        q_text, q_name = d["Q"]
        p_ast = Atom(name=p_name)
        q_ast = Atom(name=q_name)
        prem1 = p_ast
        prem2 = Not(operand=p_ast)
        conc = q_ast

        z3_res = verify_argument([prem1, prem2], conc)
        assert z3_res.status == VerificationStatus.CONTRADICTORY_PREMISES

        examples.append({
            "id": f"contra_{item_id:03d}",
            "argument": f"It is the case that {p_text}. At the same time, it is not the case that {p_text}. Therefore, {q_text}.",
            "ground_truth": "INVALID",
            "logic_pattern": "contradictory_premises",
            "difficulty": "L2",
            "premises_text": [
                f"It is the case that {p_text}.",
                f"It is not the case that {p_text}.",
            ],
            "conclusion_text": f"Therefore, {q_text}.",
            "formal_gold": {
                "premises": [prem1.to_dict(), prem2.to_dict()],
                "conclusion": conc.to_dict(),
            }
        })
        item_id += 1

    # ─────────────────────────────────────────────────────────────────────────
    # 13. Circular Reasoning (L1 - Valid in syntax, flagged in fallacy)
    # ─────────────────────────────────────────────────────────────────────────
    for d in domains[:10]:
        p_text, p_name = d["P"]
        p_ast = Atom(name=p_name)
        prem1 = p_ast
        conc = p_ast

        z3_res = verify_argument([prem1], conc)
        assert z3_res.status == VerificationStatus.VALID

        examples.append({
            "id": f"circ_{item_id:03d}",
            "argument": f"We know that {p_text}. Therefore, {p_text}.",
            "ground_truth": "VALID",
            "logic_pattern": "circular_reasoning",
            "difficulty": "L1",
            "premises_text": [f"We know that {p_text}."],
            "conclusion_text": f"Therefore, {p_text}.",
            "formal_gold": {
                "premises": [prem1.to_dict()],
                "conclusion": conc.to_dict(),
            }
        })
        item_id += 1

    # Export dataset
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(examples, f, indent=2)

    return len(examples)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "argument_dataset.json"
    count = generate_benchmark_dataset(out)
    print(f"Successfully generated {count} Z3-verified benchmark arguments -> {out}")
