BLUEPRINT: generation-fidelity-harness v1.0

ROLE AND GOAL
You are generating a single-file Python module, genvision_fidelity.py, plus a
Colab notebook wrapper. Goal: generate images through one interface at a chosen
adaptation rung (prompt, control, LoRA); score prompt-fidelity and
control-adherence SEPARATELY per task class; sweep the guidance scale to find
where fidelity saturates and where it reverses; emit one scorecard reporting,
per class, prompt-fidelity, control-adherence, cost per accepted image, and a
pay / no-pay verdict on the adaptation. A VLM judge scores the rubric only after
its per-class agreement with human labels clears a floor.

INTERFACES
1. load_generator(spec) -> Generator
   Generator.generate(prompt, control, adapter, guidance, steps, seed)
     -> {image, meta{sampler, steps, guidance, adapter, latency, provenance}}
2. load_suite(path) -> list[Task{cls, prompt, control, adapter, rubric, license}]
   classes: prompt_only, controlled_edit, style_adaptation
3. backbone(image, task) -> {text_image_align, control_agreement}  # deterministic
4. calibrate_judge(judge, labeled) -> {per_class_kappa, n}
5. judge(image, task, calib) -> {prompt_fidelity, control_adherence}  # only after AC3
6. sweep_guidance(gen, suite, calib, grid) -> [{guidance, cls, mean_fidelity}]
7. train_style_lora(gen, style_set, rank, steps) -> Adapter{provenance}
8. report(trials, sweep) -> Scorecard  # <date>_genvision.json written to runs_dir (config.json)

CONTRACTS
- Prompt-fidelity and control-adherence are scored and reported SEPARATELY,
  per class; the harness never emits a single blended quality score.
- The deterministic backbone accompanies every judge score; a judge score that
  diverges from the backbone on a class flags the judge, not the image.
- Judge calibration: per-class Cohen's kappa against a human-labeled split.
  The judge is callable only where kappa clears the floor; elsewhere the class
  is graded by the deterministic backbone alone or escalated to human.
- Determinism preempts the judge: where a deterministic verifier exists
  (masked-region SSIM for inpaint, edge IoU for structure), it grades, and the
  judge is not consulted for that axis.
- Matched budget: generators are compared at identical steps and resolution.
- cost per accepted image = (steps * per-step cost) / acceptance rate.
- saturation guidance = smallest guidance within a small margin of the class
  fidelity peak. reversal guidance = smallest guidance past the peak where
  fidelity drops beyond the margin.

CONSTRAINTS
- Runs end to end on a free Colab T4: both generators load at reduced precision;
  a LoRA trains in-session on the small licensed style set.
- All installs version-pinned; secrets (if a managed generator is the contrast)
  via environment, never in code.
- Every generation is seeded; the suite and the style set are checksum-pinned;
  all reference and style images are permissively licensed for this book.

DECISION BINDINGS
- generator = the registry's default open latent-diffusion model, or, if
  selected, the registry's flow-matching transformer or a managed API.
- control method, LoRA rank, guidance grid, judge model, kappa floor, and the
  fidelity bar come from the registry.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 14.2)
- AC1 completeness: every task runs against both generators at the matched main
  setting, and prompt_only tasks additionally run across the guidance grid; 0 crashes.
- AC2 dual metering: every generation carries prompt_fidelity AND
  control_adherence, plus steps, guidance, latency, and seed.
- AC3 judge calibration: per-class kappa clears the floor before any judge score
  is trusted; the harness REFUSES to score a class on an uncalibrated judge.
- AC4 no average: fidelity and adherence are reported separately per class; the
  harness REFUSES to emit a blended quality score.
- AC5 provenance: every generation and every adapter carries a provenance record
  (model license, training-data license class); one missing it is rejected.
- AC6 reproducibility: the scorecard carries generator specs, suite checksum,
  seed, sampler, and the guidance grid, so the result is auditable by a reader
  who never ran it.

PROHIBITIONS
- P1 Do not compare two generators at unequal steps or resolution.
- P2 Do not average prompt-fidelity and control-adherence into one score.
- P3 Do not trust a judge score before its per-class kappa clears the floor.
- P4 Do not recommend a guidance setting past the fidelity reversal point.
- P5 Do not ship a generation or an adapter without its provenance record.
- P6 Do not train a LoRA or fine-tune on data whose license forbids it.
