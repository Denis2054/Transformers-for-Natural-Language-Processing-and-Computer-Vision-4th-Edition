<h1 align="center">
Transformers for Natural Language Processing and Computer Vision, Fourth Edition</h1>
<p align="center">
  This is the code repository for
  <a href="https://www.packtpub.com/en-us/product/transformers-for-natural-language-processing-and-computer-vision-9781808655548"><em>Transformers for Natural Language Processing and Computer Vision, Fourth Edition</em></a>,
  published by Packt.<br>
  Also available on <a href="https://www.amazon.com/dp/B0HJC4VC8F">Amazon</a>.
</p>

<h2 align="center">
Build production LLM, agentic, and multimodal AI systems with RAG, MCP, evaluation, and self-hosting
</h2>
<p align="center">
Denis Rothman</p>

<p align="center">
   <a href="https://www.packt.link/Transformers" alt="Discord" title="Learn more on the Discord server"><img width="32px" src="https://cliply.co/wp-content/uploads/2021/08/372108630_DISCORD_LOGO_400.gif"/></a>
  &#8287;&#8287;&#8287;&#8287;&#8287;
  <a href="https://packt.link/free-ebook/9781808655548"><img width="32px" alt="Free PDF" title="Free PDF" src="https://cdn-icons-png.flaticon.com/512/4726/4726010.png"/></a>
 &#8287;&#8287;&#8287;&#8287;&#8287;
  <a href="https://packt.link/gbp/9781808655548"><img width="32px" alt="Graphic Bundle" title="Graphic Bundle" src="https://cdn-icons-png.flaticon.com/512/2659/2659360.png"/></a>
  &#8287;&#8287;&#8287;&#8287;&#8287;
</p>

<p align="center">Copyright 2026-2027, Denis Rothman. <strong>Last updated: December 18, 2026</strong></p>
<p align="center">See the <a href="./CHANGELOG.md">Changelog</a> for updates, fixes, and upgrades (past, present, coming).</p>
<p align="center"><strong>Status: Stable.</strong> All 18 chapter notebooks run on Google Colab (December 18, 2026).</p>

<h3 align="center"><em>Copilots generate code. They cannot grade it.</em><br>Judgment stays with the human — the metrics come from the book.</h3>

<details open>
  <summary><h2>About the book</h2></summary>
<a href="https://www.packtpub.com/en-us/product/transformers-for-natural-language-processing-and-computer-vision-9781808655548">
<img src="./media/cover.png" alt="Transformers for Natural Language Processing and Computer Vision, Fourth Edition" height="256px" align="right">
</a>

Integrated AI copilots now write a working RAG pipeline, an agent loop, or a fine-tuning script in minutes. They cannot tell you whether that retrieval design will survive a compliance review, where your agent's tool contract will fail at three in the morning, or whether the code they just produced is actually correct. **Copilots commoditized syntax. They did not commoditize judgment.**

This fourth edition is built for that judgment layer, in what the book calls the **post-discovery AI era**: the rationalization phase in which every AI deployment must defend itself with ROI, KPIs, and audit evidence. Instead of executable listings that decay in months, every chapter publishes the specification layer that *generates* code — a **semantic blueprint** you paste into the copilot of your choice — and an **evaluation harness** that grades whatever comes back against pass/fail criteria fixed before the run.

You begin with the transformer invariants that survived 2021–2026 and the deltas that matter: the KV cache, mixture-of-experts, reasoning models, inference-time compute, and context engineering. You then master the platform patterns of production AI: provider-proof gateways, the RAG retrieval contract, traced orchestration, agents and MCP, memory and its attack surface, the fine-tuning decision, guardrails, and the portable evaluation spine. Part 3 carries the franchise's computer-vision equity into the multimodal era, and Part 4 lands the system inside your own perimeter with self-hosted inference, sovereign deployment, and a certifying capstone.

Every chapter ends in a graded verdict measured on your hardware. Where a reference run failed its own criteria, the book prints the failure. **You leave with verified judgment, not code that ran once at press time.**

</details>

<details open>
  <summary><h2>The method: durable blueprints, disposable code</h2></summary>

Every technical chapter delivers the same **triple artifact**: a **blueprint** you can paste into any copilot, a **dated reference implementation** you are free to discard, and a **harness** whose verdict outlives both.

```mermaid
flowchart LR
    B["Semantic blueprint<br/>interfaces · contracts · ACs · prohibitions"] --> C["Your copilot"]
    C --> G["Generated code<br/>(disposable)"]
    G --> H["Evaluation harness<br/>golden set + acceptance criteria"]
    H --> V{"Verdict"}
    V -->|PASS| S["Dated scorecard"]
    V -->|FAIL| R["Refine the blueprint clause<br/>the failure violated"]
    R --> B
```

- **Seven-beat anatomy.** Each chapter follows the same sequence, so the book reads as one system rather than eighteen essays: the pattern and its *invariants*, a *decision matrix*, the *semantic blueprint*, a dated *reference implementation*, an *evaluation harness* with pass/fail acceptance criteria, a *failure-mode catalog*, and a *production note* on deployment, cost, and sovereignty.
- **Seven-clause blueprints.** Role and Goal, Interfaces, Contracts, Constraints, Decision Bindings, Acceptance Criteria (ACs), and Prohibitions (Ps). Appendix E gathers all eighteen in one place.
- **Nothing perishable in the code.** Global knobs live in each chapter's `config.json`; perishable facts (model IDs, prices, pins, engine bindings) live in `registry.json` with a `last_verified` stamp. When a model changes, you edit one line, not the code.
- **Frozen yardsticks.** Golden sets and probe sets are authored for this book, checksum-stamped or checksum-pinned, and never regenerated inside a harness.
- **Three-rung ladder.** Rung 1 runs every measurement on a free Colab session; rung 2 swaps in real local models or a provider key with one flag; rung 3, the Enterprise Track sidebars, scales the identical blueprint to production clusters.
- **One evaluation spine.** Each chapter exports named checks that Chapter 12 assembles into a portable spine, and Chapter 18 composes into one release gate.

</details>

<details open>
  <summary><h2>Key Learnings</h2></summary>
<ul>

<li>Instrument attention, the KV cache, MoE, and reasoning models on free-tier GPUs</li>

<li>Engineer budgeted, verified context pipelines beyond prompt engineering</li>

<li>Build provider-proof gateways, grounded RAG contracts, and guarded MCP agents</li>

<li>Defend memory against poisoning and decide fine-tuning versus context</li>

<li>Assemble a portable evaluation spine with golden sets and calibrated judges</li>

<li>Route multimodal pipelines across vision, diffusion, and document lanes</li>

<li>Serve self-hosted models with vLLM-class engines, quantization, and measured cost</li>

<li>Compose, red-team, and certify a complete sovereign production system</li>

</ul>

</details>

<details open>
  <summary><h2>Verdicts, not demos</h2></summary>

A few of the graded results the reference runs print. Your numbers will differ; the checks, the pass/fail logic, and the scorecard format will not.

- **Chapter 4:** at 0.9 reliability per unverified step, a chain falls below a coin toss at the seventh hop (0.9⁷ ≈ 0.48) — the Probability Decay Theorem of Appendix C, computed by the chapter's decay probe.
- **Chapter 8:** injection resistance **1.0** with the guards on, **0.0** with them off — zero unauthorized writes across four attacks, against a breach on every one.
- **Chapter 10:** the shipped fine-tune gains 66.7 points on its target and **fails** capability retention at 80% against a 0.9 floor. Verdict: do not merge. The book prints the failure.
- **Chapter 16:** the serving scorecard **fails** its cost bar ($0.64 against $0.50 per million tokens) at 35% utilization. The honest verdict is *rent*, not *build*.
- **Chapter 17:** **0%** leakage with entitlement enforced before ranking, against six of eight cross-tenant attacks leaking when the same system filters after ranking (dated CPU reference run).
- **Chapter 18:** the reference assembly ships at **25/25** gates green; one identity emptied at one memory seam produces five leaks and turns the release verdict to **HOLD**.

</details>

<details open>
  <summary><h2>Chapters</h2></summary>

Each chapter folder holds the notebook, `blueprint.md`, `config.json`, `registry.json`, and the golden set, with, in most chapters, the one-time authoring script that built it. The line under each notebook gives what its default run needs.

| Chapters | Colab | Kaggle | Studio Lab |
| :-------- | :-------- | :-------- | :-------- |
| **Part 1 — Transformer Foundations, Evolved** | | | |
| **Chapter 1: What Are Post-Discovery AI Era Transformers?**<br><sub>One probe set, two tracks: a frontier API and a 4-bit open-weight model, metered for quality, latency, and cost.</sub> | | | |
| <ul><li>Chapter01_probe_runner.ipynb<br><sub>T4 GPU · frontier API key for the frontier track</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter01/Chapter01_probe_runner.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter01/Chapter01_probe_runner.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter01/Chapter01_probe_runner.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 2: The Architecture: Attention, Tokenizers, Embeddings, and the KV Cache**<br><sub>Capture attention, sweep the KV cache against its formula, and measure the real context ceiling with a needle grid.</sub> | | | |
| <ul><li>Chapter02_architecture_probe.ipynb<br><sub>T4 GPU</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter02/Chapter02_architecture_probe.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter02/Chapter02_architecture_probe.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter02/Chapter02_architecture_probe.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 3: Reasoning Models and Inference-Time Compute**<br><sub>A reasoning model and a standard model at a matched token budget, swept to the plateau where thinking stops paying.</sub> | | | |
| <ul><li>reasoning_roi.ipynb<br><sub>CPU · no key (deterministic reference backend)</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| <ul><li>reasoning_roi_rung_2b.ipynb<br><sub>Rung 2: set use_reference_backend to false · T4 GPU</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi_rung_2b.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi_rung_2b.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter03/reasoning_roi_rung_2b.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 4: From Prompt to Context Engineering**<br><sub>A token-budgeted context assembler with a manifest, and the decay of unverified chains.</sub> | | | |
| <ul><li>context_assembler.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter04/context_assembler.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter04/context_assembler.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter04/context_assembler.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Part 2 — The Platform Patterns of Production AI** | | | |
| **Chapter 5: The API Layer as Contract**<br><sub>A provider-proof gateway: one interface, fallback, metering, schema validation, and a drift monitor.</sub> | | | |
| <ul><li>llm_gateway.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter05/llm_gateway.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter05/llm_gateway.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter05/llm_gateway.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 6: RAG: The Retrieval Contract**<br><sub>Hybrid retrieval with groundedness and abstention gates, graded identically across backends.</sub> | | | |
| <ul><li>rag_retriever.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter06/rag_retriever.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter06/rag_retriever.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter06/rag_retriever.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 7: Orchestration Invariants**<br><sub>A traced orchestrator: a glass-box trace at every boundary, a verification gate, and a regression diff.</sub> | | | |
| <ul><li>traced_orchestrator.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter07/traced_orchestrator.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter07/traced_orchestrator.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter07/traced_orchestrator.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 8: Agentic AI and MCP**<br><sub>A guarded agent with a bounded loop, pre-flight and post-flight moderation, attacked by an injection suite.</sub> | | | |
| <ul><li>mcp_agent.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter08/mcp_agent.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter08/mcp_agent.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter08/mcp_agent.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 9: Memory and State**<br><sub>Two-tier memory with a quarantine write gate that keeps poisoned writes out of tomorrow's context.</sub> | | | |
| <ul><li>memory_system.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter09/memory_system.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter09/memory_system.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter09/memory_system.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 10: Comparing the Benefits of Fine-Tuning and Context in Adaptation**<br><sub>A QLoRA fine-tune graded on target gain and capability retention, side by side.</sub> | | | |
| <ul><li>adaptation_decision.ipynb<br><sub>T4 GPU</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter10/adaptation_decision.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter10/adaptation_decision.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter10/adaptation_decision.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 11: Interpretability, Safety, and Guarding the Giants**<br><sub>A two-layer guardrail and an attribution probe, red-teamed with block rates paired to false-positive rates.</sub> | | | |
| <ul><li>guardrail_redteam.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter11/guardrail_redteam.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter11/guardrail_redteam.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter11/guardrail_redteam.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 12: Evaluation and Observability: The Durable Layer**<br><sub>The portable evaluation spine: 29 checks, calibrated judges, stored baselines, and a vector scorecard.</sub> | | | |
| <ul><li>evaluation_spine.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter12/evaluation_spine.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter12/evaluation_spine.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter12/evaluation_spine.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Part 3 — Multimodal Systems** | | | |
| **Chapter 13: Vision Transformers and Multimodal LLMs**<br><sub>Calibrated routing across OCR, detector, and vision-language lanes, with grounding and escalation.</sub> | | | |
| <ul><li>vision_router.ipynb<br><sub>CPU · no key (simulator)</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter13/vision_router.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter13/vision_router.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter13/vision_router.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 14: Generative Vision, Diffusion and Beyond**<br><sub>A generation-fidelity harness: matched budgets, a guidance sweep, a calibrated judge, and provenance.</sub> | | | |
| <ul><li>genvision_fidelity.ipynb<br><sub>CPU · no key (reference backend)</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter14/genvision_fidelity.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter14/genvision_fidelity.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter14/genvision_fidelity.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 15: Multimodal Pipelines in Production**<br><sub>A document pipeline that routes each segment, escalates what it cannot read, and grounds every field.</sub> | | | |
| <ul><li>docpipe.ipynb<br><sub>CPU · no key (simulated lanes)</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter15/docpipe.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter15/docpipe.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter15/docpipe.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Part 4 — Production, Sovereignty, and the Capstone** | | | |
| **Chapter 16: Self-Hosted Inference, From Quantized Laptop to Production Cluster**<br><sub>A serving-sizing harness: throughput at the SLO, KV headroom, cost per million tokens, build or rent.</sub> | | | |
| <ul><li>serving_sizing.ipynb<br><sub>CPU · no key (simulator)</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter16/serving_sizing.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter16/serving_sizing.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter16/serving_sizing.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 17: Production Architectures and Sovereign Deployment**<br><sub>ACL-aware RAG with entitlement before ranking, PII redaction, an audit log, and a cross-tenant attack suite.</sub> | | | |
| <ul><li>sovereign_rag.ipynb<br><sub>T4 GPU recommended · CPU fallback</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter17/sovereign_rag.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter17/sovereign_rag.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter17/sovereign_rag.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |
| **Chapter 18: Assembling the Production System – The Capstone Reference Architecture**<br><sub>Every blueprint composed into one system, one trace per request, and one release gate.</sub> | | | |
| <ul><li>capstone.ipynb<br><sub>CPU · no key</sub></li></ul> | <a href="https://colab.research.google.com/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter18/capstone.ipynb"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"></a><br> | <a href="https://www.kaggle.com/kernels/welcome?src=https://github.com/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter18/capstone.ipynb"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"></a><br> | <a href="https://studiolab.sagemaker.aws/import/github/Denis2054/Transformers-for-Natural-Language-Processing-and-Computer-Vision-4th-Edition/blob/main/Chapter18/capstone.ipynb"><img src="https://raw.githubusercontent.com/Denis2054/Context-Engineering-for-Multi-Agent-Systems/main/images/studio_lab.png" alt="Open In Studio Lab" height="20"></a><br> |

**Colab is the reference platform.** The notebooks mount Google Drive to keep their dated scorecards and read keys from Colab secrets. The Kaggle and Studio Lab links open the same notebooks; there, replace the Drive cell and the Colab-secrets lines with your platform's storage and secrets.

</details>

<details open>
  <summary><h2>Getting started</h2></summary>

1. Open a chapter notebook in Colab with its badge. For the chapters marked *T4 GPU*, select **Runtime > Change runtime type > T4 GPU** first.
2. Run the cells in order. An early cell downloads the book's small `github.py` helper from [`commons/`](./commons), which fetches the chapter's `config.json`, `registry.json`, and golden set from this repository. No token is needed.
3. Allow the Google Drive mount. The harnesses write dated scorecards to the `runs_dir` that `config.json` names, so the drift checks can compare today's run with the last one.
4. Read the verdict. Acceptance criteria print **PASS** or **FAIL** by name; when a build fails, refine the blueprint clause it violated and regenerate.
5. Go further. Paste the chapter's `blueprint.md` into your own copilot, run the harness on what it generates, and edit the rung flags in the downloaded `config.json` to swap in real models.

</details>

<details open>
  <summary><h2>The companion appendices</h2></summary>

Six appendices sit outside the chapter sequence. None is a prerequisite for a build; read them as a support team you can call at any point in the journey.

| Appendix | Role | Call on it when… |
| :-- | :-- | :-- |
| **A. AI as a General Purpose Technology** | the economist | someone asks why the corrections of 2024–2026 happened, or claims they prove AI failed |
| **B. The AI Factory** | the industrial analyst | Part 4 asks where a system finally lives, and what it costs to keep it there |
| **C. The Probability Decay Theorem and the Sum of Exceptions** | the mathematician | you need to know why reliability is a product and never an average |
| **D. The Delivery Function** | the delivery partner | a frontier release makes it look as though your problem was solved for you |
| **E. The Blueprint Roadmap** | the foreman | you want all eighteen blueprints, their acceptance criteria, and prohibitions in one place |
| **F. The Bridge** | the historian | you are arriving from the third edition and want the crossing dated track by track |

</details>

<details open>
  <summary><h2>Requirements for this book</h2></summary>

## Technical Requirements

To get the most out of this book, ensure you have the following background and setup:

### Knowledge Requirements
- Working knowledge of **Python** (intermediate to advanced level)
- Familiarity with **LLM APIs** and **notebook-based workflows**
- Comfort reading **JSON** configuration files and **pass/fail** test output

### Software & Platform Requirements
- A **Google Colab** account: every hands-on build runs on a free or Pro Colab session
- **Google Drive**, to keep the dated scorecards each run writes
- An **API key** for the frontier tracks, stored in Colab secrets and never printed: required for Chapter 1's frontier track, optional elsewhere (for example, Chapter 3's one-call canary or Chapter 12's frontier judge)

### Hardware Requirements
- A system capable of running a modern web browser smoothly
- A stable internet connection
- Optional: a consumer GPU for the rung 2 local-model runs; no enterprise infrastructure is required

</details>

<details>
  <summary><h2>Get to know the Author</h2></summary>

_Denis Rothman_ graduated from Sorbonne University and Paris-Diderot University. He pioneered one of the first patented word2matrix embedding algorithms and AI-powered conversational agents, and has designed and delivered AI systems in corporate production for over three decades, each measured against contractual KPI software and hardware metrics.

He is the author of ten AI titles for Packt, spanning foundational ML and explainability, the flagship Transformers line now in its fourth edition, and *RAG-Driven Generative AI*, *Building Business-Ready Generative AI Systems*, and *Context Engineering for Multi-Agent Systems*. He is the author of the Probability Decay Theorem. He views AI not as a black box but as a probabilistic engine requiring Glass-Box architecture and rigorous verification.

</details>

<details>
  <summary><h2>Other Related Books</h2></summary>
<ul>

  <li><a href="https://www.packtpub.com/en-us/product/context-engineering-for-multi-agent-systems-first-edition/9781806690053">Context Engineering for Multi-Agent Systems, First Edition</a></li>

  <li><a href="https://github.com/Denis2054/RAG-Driven-Generative-AI-2nd-Edition">RAG-Driven Generative AI, Second Edition</a> (code repository)</li>

</ul>

</details>

<details open>
  <summary><h2>Notes from author's end</h2></summary>

📝 **December 8, 2026 update.** Google Colab now runs Python 3.13: every install cell that installs `sentencepiece` now pins `0.2.1`, which ships ready-made packages for it, and a short note next to those install cells explains pip's harmless red `diffusers` message. For a detailed list of affected notebooks and all changes, see the ➡️ [CHANGELOG.md](./CHANGELOG.md)

📐 **The saved outputs are dated reference runs.** Latency and cost vary with the compute environment, so your numbers will differ; the checks, the pass/fail logic, and the scorecard format will not.

🟥 **Two saved runs fail on purpose.** Chapter 10's fine-tune fails capability retention (*do not merge*) and Chapter 16's serving scorecard fails its cost bar (*rent, not build*). They are the lessons, not bugs.

🚩 If you see anything that doesn't run as expected, raise an issue, and we'll work on it!

</details>
