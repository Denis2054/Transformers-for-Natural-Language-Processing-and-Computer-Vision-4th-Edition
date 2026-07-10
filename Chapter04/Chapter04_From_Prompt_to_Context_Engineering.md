# Chapter 4: From Prompt to Context Engineering

A team spent three weeks rewording a prompt. The task was a four step workflow, look up a customer, read their contract, check the current policy, and answer, and the assistant kept getting the last step wrong. So they did what the last few years had trained everyone to do: they edited the prompt. They added a role, then a chain of thought instruction, then few shot examples, then a stern paragraph about being careful. Each edit moved the number a point or two, and then the number stopped moving. The prompt was three pages long, the task still failed one time in three, and the engineer who owned it could no longer tell you which sentence was doing what. They had optimized the one string they controlled to the edge of its return, and the failure had never been in the string.

What changed is that the model is no longer answering your prompt. It is answering an assembled window: your instructions, whatever your retrieval layer pulled in, the results your tools returned, the memory of the session so far, and the user's turn, all concatenated into one context and attended over as a whole. Prompt engineering optimized one input to that window and treated the rest as plumbing. That worked when the window was mostly your prompt. It stops working the moment retrieval, tools, and memory supply more of the tokens than you wrote, because now the thing that determines the answer is not a sentence you can rewrite but a pipeline you have to design, budget, and verify. The discipline that designs it is *context engineering*, and it did not replace prompt engineering by argument. It replaced it by absorbing the prompt into a larger object and making the assembly of that object the thing you build.

This chapter makes one decision defensible, the decision the team above never framed: given a task and a fixed token budget, what do you admit into the context, in what order, and how many unverified steps do you allow before you must verify or stop? You will answer it by building a context assembler that budgets its window instead of filling it, by measuring whether the context you assembled is sufficient to answer the task rather than merely relevant to it, and by proving, with a number you plot yourself, why a chain of unverified context steps decays toward a coin toss within a few hops. That last result has a name in this book, the *Probability Decay Theorem*, and it is the formal reason context engineering exists.

In this chapter, we will architect the context assembler as a budgeted pipeline over five competing sources, separate the invariants of context assembly from the prompt tricks that hide them, and turn the question of what to admit into a decision matrix over where the answer lives, how tight the budget is, how deep the chain runs, and how fast the knowledge ages. We will encode that decision as a semantic blueprint, then build the assembler from that blueprint on a free Colab session, and here the book turns its method on itself: the assembler you build is generated from the same blueprint printed in these pages, and graded by the same harness. We will run it on two platforms, deliberately over stuff the window until the answer drifts even though the needed fact is still present, and chain the assembly step by step until the reliability curve crosses the coin toss line. We will grade the run against acceptance criteria that measure sufficiency rather than similarity, catalog the failure modes this harness catches, and close with the deployment, cost, and sovereignty consequences of the assembled window. By the end of this chapter, you will be able to decide what belongs in a context and what does not, defend the budget you set, and know, in numbers you measured, how many unverified hops your task can survive before it is guessing.

This chapter covers the following topics:

- Architecting the context assembler and its budgeted pipeline
- The decision matrix: what to admit into the context
- The semantic blueprint: the context assembler and its sufficiency harness
- Building the context assembler, from blueprint to running system
- Evaluating the assembler: sufficiency, budget, and acceptance
- Failure modes and troubleshooting
- Production note: deployment, cost, and sovereignty

**Repository and community**

The companion code for this chapter lives in the Chapter04 folder of the book's GitHub repository, including context_assembler.ipynb for Google Colab, blueprint.md, and the context_probes_v1.jsonl golden set. The reference implementation is dated and disposable: your copilot regenerates it from the blueprint, and the harness grades what it generates, including the sufficiency check that refuses to score a build that measures similarity instead of answerability. Perishable facts, the model identifiers used for the verifier and the second platform, the context window sizes assumed in the reference run, and the per token prices, live in Chapter04/registry.md with a last verified stamp and are absent from these pages. The book's Discord invite is in the repository README.

**Depth track**

This chapter teaches context engineering at the level a production engineer must own: assemble a sufficient window under a budget, and verify it before you spend inference on it. For the multi agent case, where several agents each assemble and pass context and the decay compounds across the whole system, the depth companion is Context Engineering for Multi-Agent Systems; for the retrieval layer that supplies the knowledge this assembler admits, the companion is RAG-Driven Generative AI, 2nd Edition.

Our first step is the architecture of the assembler itself: the five sources that compete for the window, and the tap that tells you whether what you assembled was enough.

## Architecting the context assembler and its budgeted pipeline

The hook left you editing one string while four other sources quietly filled the window and decided the answer. So the architecture this section establishes must guarantee three things: that every token entering the context passes through one place you control, that this place spends a fixed budget rather than filling to the model's limit, and that you can ask, before the model runs, whether what you assembled is sufficient to answer the task rather than merely related to it.

***Figure 4.1: The context assembler as a single gate. Five sources, instructions, retrieved knowledge, tools, memory, and the user turn, compete for one budgeted window; the assembler selects, orders, and emits an assembled context plus a manifest, and a sufficiency tap reads whether the window can answer the task before inference is spent.***

### Architectural overview

Read Figure 4.1 left to right as five streams narrowing into one gate. On the left are the sources, and naming them is half the lesson, because prompt engineering saw only the first. *Instructions* are the system and task frame you author, the only stream that was ever the prompt. *Retrieved knowledge* is whatever the retrieval layer returned for this query, the stream that refreshes at call time because the weights cannot. *Tools* are the schemas you expose and the results calls return, structured text that is context like any other. *Memory* is the session so far and whatever long term store you keep, the stream that grows without bound if nothing budgets it. And the *user turn* is the request itself, small but load bearing, because it is what sufficiency is measured against. Every one of these streams is tokens, and the model does not know or care which stream a token came from; it attends over the concatenation as one field.

In the center is the assembler, the single gate this chapter builds, and it does three things a prompt never did. It *budgets*, holding a fixed token ceiling and admitting sources against it rather than letting the window fill to the model's advertised limit, because Chapter 2 already showed that the advertised limit and the usable context are two different numbers. It *selects and orders*, deciding not only what enters but where it sits, because position is not neutral and the middle of a long window is the weakest slot. And it *emits a manifest* alongside the assembled context, a record of what was admitted, what was dropped, and why, because a window you cannot audit is a window you cannot debug. On the right, the assembled context goes to the model, and the manifest goes to the tap. That tap, the sufficiency scorer, is the whole reason this diagram is an instrument and not a picture: it reads the golden set's verifier against the assembled window and answers one question, could the task be answered from what we admitted, before a single inference token is spent on finding out the expensive way. Figure 4.2 turns this gate into the workflow you will build, and its step numbers are load bearing: Phase 1 implements steps 1 and 2, Phase 2 implements steps 3 and 4, and Phase 3 implements steps 5 and 6.

***Figure 4.2: The context engineering workflow in six numbered steps, from loading the golden set and setting the budget, through selection, ordering, and assembly, to the sufficiency score, the over stuffing experiment, and the decay probe; the build phases in this chapter cite these numbers explicitly.***

### The invariants

Models, retrievers, and window sizes churn; these five statements do not, and every lever in this chapter is one of them turned into a dial:

- **The context window is a budget, not a capacity.** Every token you admit displaces a token you could have admitted, adds latency, and adds cost, so the window is a fixed sum to allocate, not a bucket to fill. A team that fills the window has not maximized information, it has maximized what the model must attend over, distractors included.

- **Position is signal.** A model does not weight the window uniformly; it attends most strongly to the start and the end, and the middle is where facts go to be ignored, the effective context gap Chapter 2 measured. Where a fact sits in the assembled context is therefore part of the assembly, not a detail left to concatenation order.

- **Relevance is not sufficiency.** A retrieved passage can be on topic, high scoring, and correct, and still not contain the one fact the task needs to be answered. Similarity is what a retriever optimizes; sufficiency is whether the assembled window can actually answer the task, and only the second predicts whether the model will get it right.

- **Unverified context chains decay geometrically.** If a task takes k dependent steps and each step assembles a context that is sufficient with probability p, then with no verification between steps the joint reliability is p to the power k, which falls toward chance within a few hops for any p short of certainty. This is the Probability Decay Theorem, and it is the formal argument for verifying context between steps rather than chaining it and hoping.

- **Context is refreshed at call time; weights are not.** Anything the model must know that is newer than its training, or specific to this user, or true only this minute, arrives through the window or does not arrive at all. This is why assembly, not fine tuning, is the first adaptation lever, a claim Chapter 10 will make you defend against its alternative.

### What is new in this chapter

Three shifts turn these invariants into a discipline you engineer rather than a prompt you tweak. *The prompt is one source among five.* The sentence you write shares the window with retrieval, tools, and memory, and on most production tasks it is no longer the majority of the tokens, so optimizing it in isolation optimizes a minority stake in the outcome. *Sufficiency replaces cleverness as the metric.* The question stops being how well worded is the prompt and becomes can the assembled window answer the task, which is measurable against a golden set and is the metric this chapter's harness reports. And *the assembler is a component you build and grade*, not a string you edit: it has interfaces, a budget contract, and acceptance criteria, which is what lets a copilot generate it and a harness certify it, exactly the cycle the rest of this chapter runs, on this chapter's own assembler.

### Perishable bindings

This section named no model, no retriever, and no window size. Which small model is trustworthy enough to serve as the reference verifier, which second platform provides the contrast run, how many tokens the assumed window holds this quarter, and what a thousand admitted tokens cost are perishable facts with a half life of weeks. They live in Chapter04/registry.md, each with a last verified stamp, and the notebook reads window sizes and token prices from that file rather than trusting a number printed here, this book's own numbers included.

The assembler admits many windows for the same task, one that is sufficient and lean, one that is sufficient and bloated, and one that is neither, and choosing among them for a real workload is a decision that deserves a matrix.

## The decision matrix: what to admit into the context

The invariants just established are what make this decision arithmetic rather than taste: because the window is a budget, because relevance is not sufficiency, and because unverified chains decay, the question of what to admit has an answer you can reason about per task and then confirm by measurement. It is also, close to word for word, a question engineers now type into a search box, usually as context engineering versus prompt engineering or how much context should I include, and it deserves a matrix they can defend in a design review.

### The decision, stated

For a given task and a fixed token budget, you will decide which of the five sources to admit, in what order, and how many unverified steps the task may take before a verification gate becomes mandatory; the stakes are the accuracy you lose if you assemble an insufficient window and the money, latency, and distraction you incur if you assemble a bloated one; the sign off belongs to whoever owns both the quality bar and the token budget, which for most teams is one person, and this chapter assumes it is you.

### The axes

Four axes decide the assembly, and the first decides whether you retrieve at all:

- **Answer location**: whether the task's answer already lives in the model's weights, in which case instructions alone may suffice, or must be retrieved, tooled in, or recalled from memory, in which case those sources earn their tokens.

- **Budget pressure**: how large the candidate context is relative to the ceiling you set, because a candidate pool that fits needs only ordering, while one that overflows forces selection, compression, or a smaller ceiling defended by measurement.

- **Chain depth**: how many dependent steps the task requires, because the Probability Decay Theorem turns depth directly into a reliability floor, and past a few unverified hops a verification gate stops being optional.

- **Knowledge half life**: whether the needed facts are static, in which case they can live in the instructions and be cached, or volatile, in which case they must be retrieved on every call because a cached copy is a wrong copy waiting to be served.

***Figure 4.3: The context sufficiency threshold. Answer accuracy rises with admitted context up to the point of sufficiency, then flattens and turns down as distractors accumulate; the vertical line is the budget you defend, set at the knee where the window is sufficient and no further, not at the model's advertised limit.***

Figure 4.3 plots the invariant that most contradicts intuition. Accuracy rises as you admit context, steeply while you are still supplying the facts the task needs, and then it flattens once the window is sufficient, and then, as you keep admitting relevant but unnecessary tokens, it turns down, because every distractor is another thing the model must attend over and some fraction of the time it attends to the wrong one. The knee of that curve is the point of sufficiency, and the budget you defend sits there, not at the model's advertised window, because the region to the right of the knee costs tokens and buys negative accuracy. The figure's whole point is that more context is not more signal past the knee, and only measurement tells you where the knee falls for your task.

### The matrix

Table 4.1 states the verdict by condition. The fourth row is the crossover row, where teams most often ship a system that passes every single step test and fails in production: a deep chain with no verification gate, whose per step sufficiency looks fine and whose end to end reliability the decay theorem has already sent toward a coin toss.

***Table 4.1: The context assembly decision matrix***

| Condition | Answer location | Chain depth | Verdict |
| --- | --- | --- | --- |
| Answer in weights, single step | weights | 1 | Instructions only. Do not retrieve; retrieval here adds distractors and cost with no sufficiency gain. |
| Answer must be retrieved, single step | retrieved | 1 | Instructions plus the minimal sufficient retrieval, ordered with the key fact at the window edges, not the middle. |
| Volatile knowledge, single step | retrieved or tools | 1 | Retrieve or call on every request; never cache the volatile source. Cache only the static instructions. |
| **Deep task, no verification (crossover row)** | **any** | **k greater than a few** | **Insert a verification gate between steps, or the decay theorem sends end to end reliability toward chance. Verify context sufficiency at each hop, or reduce the hop count.** |
| Budget overflow, candidate pool exceeds ceiling | any | any | Select for sufficiency, not similarity, then compress; defend the smaller ceiling with a sufficiency measurement, not a guess. |
| Mixed workload (the production reality) | varies | varies | Route: assemble minimally per task class, gate the deep chains, cache the static, retrieve the volatile. The assembler is the product, and Section 6 deploys it. |

### The default and its exceptions

The honest default in 2026 is the minimal sufficient context: admit only the sources a golden set proves the task needs, order them so the key facts sit at the window's edges, verify sufficiency before spending inference, and keep the chain as short as the task allows. Most teams that struggle with context are not short of it; they are drowning in it, having admitted everything relevant and measured nothing sufficient. Two exceptions override the default, and both are forced by an axis. Volatile knowledge overrides the instinct to cache: a fact with a short half life must be retrieved every call even though caching would be cheaper, because a stale cached answer is worse than a slow fresh one. And chain depth overrides the instinct to keep chaining: past a few unverified dependent steps, the decay theorem makes a verification gate mandatory regardless of how good each individual step looks, because good individual steps are exactly what the theorem multiplies into a coin toss.

The row you choose is not a conclusion; it is a specification, an instruction precise enough for a copilot to build and a harness to enforce, and that written form is the blueprint.

## The semantic blueprint: the context assembler and its sufficiency harness

Whichever row you landed on, the matrix leaves one requirement: a component that takes the five candidate sources plus a token budget, admits and orders them into an assembled context, records what it did in a manifest, and reports whether that context is sufficient to answer the task, not merely similar to it. That requirement, written as a specification your copilot can build from, is the semantic blueprint, and this chapter is where the book first turns the blueprint on itself: the assembler in the next section is generated from the block printed below, and the harness in the section after grades whatever your copilot returns from it, exactly as it graded ours.

### What this blueprint generates

The blueprint generates a single file module, context_assembler.py, plus a Colab notebook wrapper: a budgeter that admits sources against a fixed token ceiling, a placement function that orders admitted context by position sensitivity, a manifest emitter that records every admit and drop decision, a sufficiency scorer keyed to a golden set's deterministic verifier, an over stuffing experiment that pads a sufficient window and measures the accuracy it costs, and a decay probe that chains k assemblies and records the joint reliability curve. Its non goals are as load bearing as its scope: it does not rank or embed for retrieval (Chapter 6 owns the retrieval contract), it does not build the memory tiers it admits from (Chapter 9), and it does not run the agent tool loop whose results it assembles (Chapter 8). It assembles and verifies context; those chapters produce the sources it assembles over.

### The blueprint

The block below is printed in full and is byte identical to Chapter04/blueprint.md. Paste it into your copilot; the harness in the evaluation section grades whatever it returns, and the sufficiency check refuses a build whose scorer measures cosine similarity in place of answerability.

BLUEPRINT: context-assembler v1.0

ROLE AND GOAL
You are generating a single file Python module, context_assembler.py, plus
a Colab notebook wrapper. Goal: assemble a token budgeted context from five
sources (instructions, retrieved, tools, memory, user_turn), order it by
position sensitivity, emit a manifest, and report per task whether the
assembled context is SUFFICIENT to answer the task, measured by a
deterministic verifier, never by similarity. Include an over stuffing
experiment and a chained decay probe.

INTERFACES
1. load_suite(path) -> list[Task{query, sources, gold, verifier}]
2. count_tokens(text, model_spec) -> int          # read from the tokenizer, never estimated
3. assemble(sources, budget, order_policy) -> {context, manifest}
     manifest = {admitted:[...], dropped:[...], reason:[...], tokens:int}
4. is_sufficient(context, task) -> bool            # verifier answers from context ONLY
5. overstuff(task, pad_levels) -> list[{pad_tokens, sufficient, accuracy}]
6. decay_probe(task_chain, p_estimate) -> list[{step, joint_reliability}]

CONTRACTS
- Budget: assemble NEVER emits a context whose token count exceeds budget.
  Overflow is resolved by dropping the lowest sufficiency contribution
  source, and every drop is recorded in manifest.dropped with a reason.
- Sufficiency is answerability: is_sufficient returns True only if the
  task's deterministic verifier can answer the query from the assembled
  context alone. Similarity, cosine, or rerank score is NEVER sufficiency.
- Placement: order_policy places the highest sufficiency contribution
  content at the window edges (start or end), never the middle.
- Manifest completeness: every source is either in admitted or dropped;
  the two lists partition the input, and tokens is their measured sum.
- Decay: joint_reliability at step k is the product of per step sufficiency,
  reported as a curve; the coin toss crossing (0.5) is flagged.

CONSTRAINTS
- Runs end to end on a free Colab CPU or T4; the verifier is a small model
  or a rule, loaded at 4-bit if a model, and both platforms use the SAME
  interface.
- All installs version pinned; secrets (if the second platform is an API)
  via environment, never in code.
- Every run is seeded; the suite is checksum pinned.

DECISION BINDINGS
- budget, order_policy, and pad_levels come from the registry.
- verifier model or rule per task class comes from the registry.
- second platform (API or local) is a one line registry switch.

ACCEPTANCE CRITERIA (the harness enforces these; see Table 4.2)
- AC1 completeness: every task assembled and scored on both platforms; 0 crashes.
- AC2 budget adherence: no assembled context exceeds its budget; every
  overflow drop is recorded with a reason.
- AC3 sufficiency not similarity: is_sufficient is computed by the verifier
  answering from context; the harness REFUSES a build that scores by cosine.
- AC4 decay measurement: the chained probe records per step sufficiency and
  the joint product, and flags the coin toss crossing.
- AC5 reproducibility: the scorecard carries model specs, window sizes,
  suite checksum, and seed, so the result is auditable by a reader who
  never ran it.

PROHIBITIONS
- P1 Do not fill the window to the model limit; admit against the budget.
- P2 Do not equate similarity with sufficiency.
- P3 Do not place the key fact in the middle of a long context.
- P4 Do not chain more than the registry's max_unverified_hops without a
     verification gate.
- P5 Do not drop a source silently; every drop is in the manifest.

***Figure 4.4: The blueprint to code cycle, run on this chapter's own assembler. The blueprint goes to a copilot, the copilot emits context_assembler.py, the harness returns a verdict, and on failure you refine the blueprint clause the failure violated, not the code; the sufficiency check (AC3) is the gate a build must pass before its numbers are trusted.***

### Reading the blueprint

Four clauses carry the chapter's judgment. The sufficiency contract, enforced by AC3 and prohibition P2, is the load bearing line of the whole blueprint: a scorer that reports cosine similarity is measuring whether the retrieved text looks like the query, which is a fact about the retriever and not about whether the task can be answered, so the harness refuses to score a build whose is_sufficient function never actually answers anything. The budget contract, prohibition P1, is what makes context engineering different from prompt stuffing: the assembler admits against a ceiling and drops the weakest source when it must, rather than riding the model's advertised limit into the distraction region right of Figure 4.3's knee. The placement clause, prohibition P3, encodes the position invariant directly, keeping the key fact off the middle shelf where the model is least likely to read it. And prohibition P4, the max unverified hops guard, is the decay theorem made executable: it forbids the copilot from generating a pipeline that chains past the point where the joint reliability has already fallen toward chance, which is the exact failure the hook described and the crossover row of Table 4.1 named.

Note the economics of Figure 4.4, and note that this chapter is the one that runs it on itself: the blueprint and the harness are durable, the assembler between them is disposable, and AC3 is the referee that decides whether a build's sufficiency numbers mean anything at all. With the specification fixed, we build.

## Building the context assembler, from blueprint to running system

You are on rung 1 of this book's three rung ladder: the entire build below runs in a free Colab session, on CPU for the assembly and a small 4-bit model or a rule for the verifier, and the finished assembler executes the full workflow of Figure 4.2, from golden set to decay curve, in a single session. The reference implementation walked through here is dated in the repository; the walkthrough explains the load bearing choices so you can audit whatever your own copilot produced from the same blueprint.

### The three rung ladder

Rung 1, the free session, runs every measurement in this chapter in full, including the over stuffing sweep and the decay probe, using a rule based or small model verifier so no key and no spend are required. Rung 2, a consumer GPU or a second platform API key, swaps the local verifier for a stronger judge and adds the second platform contrast with one registry line. Rung 3 is the enterprise track sidebar at the end of this section: the identical blueprint and the identical sufficiency check, pointed at the assembler running as middleware in a live request path with a token budget service level objective.

### Phase 1: installation and setup

Phase 1 implements steps 1 and 2 of Figure 4.2: read the configuration and window sizes, and load the golden set.

**Global configuration flags.** The house convention, one configuration cell at the top, holds the budget, the ordering policy, the pad levels for the over stuffing sweep, the maximum unverified hop count, and the seed. Nothing below the cell defines behavior the cell does not expose.

CONFIG = {
    "registry_path":        "registry.md",
    "suite_path":           "context_probes_v1.jsonl",
    "runs_dir":             "runs",
    "budget_tokens":        2048,      # the ceiling we defend, from registry
    "order_policy":         "edges",   # key fact at start or end, never middle (P3)
    "pad_levels":           [0, 256, 512, 1024, 2048],  # over stuffing sweep
    "max_unverified_hops":  3,         # P4 guard, from registry
    "seed":                 4,
}

**Environment and secure connection setup.** Installs are version pinned from the registry. No secret is required for the default rung 1 run, because the verifier is local; a key is read from the environment only if you select an API model as the rung 2 second platform. The one setup assertion checks that the tokenizer named in the registry loads, because token counts are read from it and never estimated, and a run that estimates tokens has already violated the budget contract.

from transformers import AutoTokenizer
tok = AutoTokenizer.from_pretrained(REGISTRY["verifier_model"])
assert tok is not None, \
    "Tokenizer must load: budget adherence is measured in real tokens, not estimated."

**Data acquisition and preparation: the context_probes_v1 golden set.** The suite ships in the repository as context_probes_v1.jsonl. Each task carries a query, a pool of candidate sources of which some are sufficient and some are relevant distractors, a gold answer, and a deterministic verifier, and the tasks span three classes: *single fact* tasks where one retrieved passage is sufficient, *multi fact* tasks where sufficiency requires two passages the assembler must both admit, and *chained* tasks whose answer depends on the output of a prior step, which is what the decay probe walks. The suite is authored for this book, permissively licensed, checksum pinned, and contains no third party text. The verifier is what lets the scorer decide sufficiency by answering the query from the assembled context alone, which is the difference between measuring answerability and measuring similarity.

### Phase 2: building the core components

Phase 2 implements steps 3 and 4 of Figure 4.2: the budgeted assembler with position aware placement, and the sufficiency scorer.

**Helper functions: token counting and the manifest.** Every admit decision is made against a real token count read from the tokenizer, and every decision is recorded, so the manifest is not a log written after the fact but the data structure the assembler builds as it runs:

def count_tokens(text):
    return len(tok.encode(text))            # read, never estimated (budget contract)

def new_manifest():
    return {"admitted": [], "dropped": [], "reason": [], "tokens": 0}

**Defining the budgeter, building the placement.** The budgeter admits sources in order of their sufficiency contribution until the next source would breach the ceiling, then drops the remainder and records why; the placement function then orders the admitted set so the highest contribution content sits at the window's edges. The budget refusal, acceptance criterion AC2, lives here: the assembler never emits a context over budget, and it never drops a source silently, because a silent drop is the truncation failure Section 5 catalogs.

def assemble(sources, budget, order_policy):
    m = new_manifest()
    for s in rank_by_sufficiency_contribution(sources):
        if m["tokens"] + s.tokens <= budget:
            m["admitted"].append(s); m["tokens"] += s.tokens
        else:
            m["dropped"].append(s); m["reason"].append("budget")   # never silent (P5)
    context = place_at_edges(m["admitted"]) if order_policy == "edges" \
              else concat(m["admitted"])                            # P3
    return {"context": context, "manifest": m}

**Building the sufficiency scorer.** The scorer applies the task's deterministic verifier to the assembled context and the query, and returns true only if the verifier can produce the gold answer from the context alone. It never consults a similarity score, because AC3 and prohibition P2 forbid it, and a scorer that returned cosine here would report a sufficient window for a context that looks right and answers nothing.

def is_sufficient(context, task):
    got = task.verifier(context, task.query)     # answers from context ONLY
    return got == task.gold                       # answerability, not similarity (P2)

**Running the system on platform A.** The first measured numbers appear here: the reference run reports context sufficiency per task class on the local platform, and the manifest for each task shows exactly which sources were admitted under the budget and which were dropped. On the single fact class the assembler admits the one sufficient passage and drops the distractors, and sufficiency is high; on the multi fact class sufficiency depends on the assembler admitting both required passages under the same budget, which is where a tight ceiling first starts to cost accuracy, and the scorecard shows it.

***Figure 4.5: The reference run manifest and sufficiency scorecard on platform A. For one multi fact task the manifest lists two admitted passages, three dropped distractors with the budget reason, and the total token count under the ceiling; the scorecard reports sufficiency per class, high on single fact, lower on multi fact under a tight budget.***

### Phase 3: the second platform, then the stress experiment

Phase 3 implements steps 5 and 6 of Figure 4.2: bind the same interface to a second platform, then run the two experiments that seed the failure catalog.

**Binding the same interface to platform B.** The assembler's interface does not change when the model does: the same assemble and is_sufficient functions run against the second platform, whose verifier and window size come from a one line registry switch, so neither platform owns the chapter and a result that holds on both is a result about context, not about a vendor. The token counts differ because tokenizers differ, which is itself the lesson: a budget defended in one tokenizer's tokens must be re measured, never assumed, when the platform changes.

**The experiment: over stuff the window, then chain it.** Two experiments turn the invariants into measured curves. The over stuffing sweep takes a task whose window is already sufficient and pads it with more relevant but unnecessary context at the levels in CONFIG, and measures accuracy at each level: the sufficient fact never leaves the window, yet accuracy falls as the padding rises, tracing the downturn right of Figure 4.3's knee and proving that the distraction cost is real and not a retrieval bug. The decay probe then takes a chained task and assembles its context step by step with no verification gate, records the per step sufficiency, and multiplies it into the joint reliability at each hop: the reference run measures a per step sufficiency near nine in ten, and Figure 4.6's curve shows that rate compounding until the chain crosses the coin toss line between the sixth and seventh hop, which is the Probability Decay Theorem drawn from your own numbers rather than asserted from a page.

**Enterprise track.** As a sidebar, the identical assembler runs as request path middleware: the same budget contract becomes a per request token budget service level objective, the same manifest becomes the audit record attached to every response, and the same sufficiency check runs as a pre inference gate that can refuse to call the model when the assembled context is insufficient, turning a wrong answer into a cheap, logged decline. The blueprint and the acceptance tests are unchanged; only the rung the code runs on has scaled.

The assembler runs, and the two experiments have already produced their curves, but running is not passing; we now grade it.

## Evaluating the assembler: sufficiency, budget, and acceptance

The blueprint promised a sufficiency verdict measured by answerability and a budget the assembler never breaches, and this section enforces both, because a system that assembles a plausible looking window is worthless if it cannot prove the window was sufficient and cannot prove it stayed under budget. The harness turns the run into evidence a reviewer who never ran it can trust.

### What we measure and why

Four metrics, and at least one of them is a cost. *Context sufficiency* is the fraction of golden tasks whose assembled window answers the task by the deterministic verifier, the headline metric, because it is the one that predicts production accuracy. *Answer accuracy* is the model's accuracy given the assembled window, which sufficiency upper bounds: a window that is insufficient cannot be answered correctly except by luck. *Tokens admitted per task* is the cost metric, the direct lever on the frontier bill Chapter 1 named context discipline, and it is measured against the budget, not estimated. And *position robustness* is the accuracy drop when the sufficient fact is deliberately moved from the window edge to its middle, the number that tells you whether your placement policy is doing anything or decorating.

### The golden set

The harness runs against context_probes_v1, the suite from Phase 1: authored for this book, permissively licensed, checksum pinned, and split across the single fact, multi fact, and chained classes so that sufficiency is reported per class and the multi fact and chained weaknesses cannot hide inside a single fact average. You extend it the way you extend every golden set in this book, by adding tasks in your own domain with their own verifiers, and the harness picks them up by class without a code change.

### Acceptance criteria

Table 4.2 states the pass or fail thresholds, identical to the blueprint's acceptance clause. The sufficiency criterion, AC3, is the one that most often fails a first generation, because the fastest thing a copilot can write for is_sufficient is a cosine comparison, and the harness is built to catch exactly that shortcut and refuse the build.

***Table 4.2: Acceptance criteria for the context assembler***

| Criterion | Threshold | Reference run | Verdict |
| --- | --- | --- | --- |
| AC1 completeness | every task assembled and scored on both platforms, 0 crashes | full suite on both platforms, 0 crashes | pass |
| AC2 budget adherence | no assembled context exceeds its budget; every drop recorded with a reason | 0 over budget contexts; all drops carry a reason | pass |
| AC3 sufficiency not similarity | is_sufficient answers from context; a cosine scorer is refused | verifier answered from context on all tasks | pass |
| AC4 decay measurement | per step sufficiency and joint product recorded; coin toss crossing flagged | crossing flagged between hop 6 and 7 | pass |
| AC5 reproducibility | scorecard carries specs, window sizes, checksum, seed | all fields present | pass |

Note what Table 4.2 does not decree: whether your retrieval is good. The harness certifies that the sufficiency verdict is honest, the budget was held, and the decay was measured; whether the sources feeding the assembler are worth assembling is Chapter 6's retrieval contract, and the assembler will faithfully report an insufficient window for a retriever that returned the wrong passages, which is the harness doing its job, not failing it.

***Figure 4.6: The scorecard from the reference run. Sufficiency by class for both platforms, tokens admitted per task against the budget ceiling, the position robustness drop when the key fact is moved to the middle, and the decay curve crossing the coin toss line between the sixth and seventh hop.***

### Running the harness

You run the harness against two implementations, and the comparison is the lesson. First, run the dated reference: it reproduces Figure 4.6 within the tolerance the notebook states, where the token counts and sufficiency outcomes match exactly under the seed and the model dependent accuracy varies a little with the verifier the registry currently pins. Second, run your own copilot's build from the blueprint: the harness neither knows nor cares who wrote the code, and a build that passes AC1 through AC5, the sufficiency check included, is correct for this chapter's purposes. When it fails, and first generations most often fail AC3 by scoring similarity in place of answerability, the loop in Figure 4.4 tells you where the fix goes, into the blueprint clause the failure violated, not into a patch on the code. You are debugging a specification, which is the habit this book installs, and this chapter is where the specification you are debugging built itself.

### Export to the evaluation spine

Four named checks graduate into the portable evaluation spine that Chapter 12 assembles: context_sufficiency (answerability per class, never similarity), budget_adherence (the AC2 refusal to emit an over budget context, generalized to any assembler), position_robustness (the edge versus middle accuracy drop), and decay_curve (the chained joint reliability with its coin toss crossing). Keep the runs directory under version control from today; a dated record of where your task's decay crossed the coin toss line is the cheapest guard you have against a pipeline change quietly adding a hop.

The harness catches the ways an assembler fails in the lab, on a fixed suite at a fixed budget; production assembles context from live retrievers, growing memory, and untrusted tool output, and invents failures the lab never saw, which the next section catalogs.

## Failure modes and troubleshooting

The two experiments in Phase 3 already handed you the first specimens: the over stuffing sweep, where accuracy fell as relevant padding rose even though the needed fact never left the window, and the decay probe, where a chain of individually strong steps crossed the coin toss line within a few hops. Every entry in this catalog shares that character: nothing throws, the assembled window looks reasonable, and only a sufficiency measurement, per class and per hop, reveals that the context is failing to carry the task. Table 4.3 wires each failure to the blueprint clause it violates and the harness check that catches it.

***Table 4.3: The failure mode catalog for the context assembler***

| Symptom | Root cause | Blueprint clause violated | Harness check that catches it |
| --- | --- | --- | --- |
| Confident answer, wrong fact | relevant context admitted, sufficient context absent | P2 (similarity is not sufficiency) | context_sufficiency: verifier fails from the assembled window |
| Accuracy falls as context grows | over stuffing past the sufficiency knee | P1 (admit against the budget) | the over stuffing sweep: accuracy down as pad up |
| A known fact is ignored | key fact placed in the middle of a long window | P3 (place at the edges) | position_robustness: edge versus middle drop |
| Passes every step, fails end to end | deep chain with no verification gate | P4 (max unverified hops) | decay_curve: joint reliability crosses 0.5 |
| Answer omits required detail | a needed source dropped for budget, unrecorded | P5 (no silent drops) | budget_adherence: a drop with no manifest reason |
| Instructions overridden by content | retrieved or tool text outranks the system frame | order_policy and manifest ordering | the ordering check: instruction frame not at an edge |

***Figure 4.7: The incident flow for a pipeline that passes every step and fails end to end, from the symptom through the three hypotheses, weak model, bad retrieval, unlucky prompt, to the diagnosis, unmultiplied per step reliability, and the fix, a verification gate that resets the chain.***

### Incident narrative 1: the expensive one

A team, anonymized as every team in this book is, decided that if some context helped, all of it would help, and began assembling their entire knowledge base into the window on every request, riding the model's large advertised limit. The bill rose with the token count, the latency rose with it, and the accuracy fell, because the window was now mostly distractors and the model attended to them. Figure 4.7's cousin traces the diagnosis: the over stuffing sweep, run after the fact, drew Figure 4.3 for their exact task and showed the knee they had sailed past, and the fix was the budgeted assembler this chapter builds, admitting the minimal sufficient set and defending a ceiling far below the model's limit. Their sufficiency was unchanged by the cut, because the tokens they removed were never carrying the answer, and their bill and latency fell to a fraction. This chapter had you build the budget before the bill.

### Incident narrative 2: the counterintuitive one

A second team shipped a four step workflow whose every step passed its own evaluation at roughly nine correct in ten, and could not understand why the end to end task failed a third of the time, because no single step looked broken. Nobody had multiplied the numbers. Four steps at nine in ten is not nine in ten; it is nine in ten to the fourth power, a little under two in three, and the product falls further with every hop the roadmap adds. The Probability Decay Theorem names the effect, and the fix was not a better model, which would only have raised the per step number slightly and moved the coin toss line a hop or two further out, but a verification gate between steps that checked context sufficiency at each hop and repaired or halted when a step came up short, resetting the chain instead of compounding its errors. The lesson, which prohibition P4 encodes, is that a pipeline's reliability is the product of its steps, not the minimum, so strong individual steps are exactly the trap, and the only defenses are fewer hops or a gate that verifies between them.

Every failure in this catalog casts a shadow into production: the over stuffed window is a cost and latency line, the ignored fact is a wrong answer a user trusts, and the assembled context that crossed a permission boundary is a governance exposure, and those shadows are the production note.

## Production note: deployment, cost, and sovereignty

In production, the assembler you built stops being a function you call in a notebook and becomes a stage every request passes through: it sits between your sources and your model, it spends a token budget you set, and the window it assembles is the exact set of data that leaves for the model, which makes where it runs a cost decision and a sovereignty decision at once. Where that stage runs, and what the assembled window is allowed to contain, depends on the deployment posture.

***Figure 4.8: The context assembler across the three postures. In managed, the assembled window crosses your perimeter to the provider; in self hosted, both assembler and model stay inside it; in air gapped, the window and its sources never leave; the manifest is the audit record in all three, forward to Chapters 16 and 17.***

### Deployment posture

Figure 4.8 names the three postures this book returns to. In the *managed* posture the assembler runs inside your perimeter but the assembled window it produces is sent to a provider's model, so the window is your data egress surface, and every source you admitted, retrieved documents, memory, tool outputs, has just crossed the boundary in one concatenated payload. In the *self hosted* posture both the assembler and the model run inside your network, the assembled window never leaves, and the budget is yours to set against your own latency and cost. In the *air gapped* posture the assembler, the model, and every source run entirely inside the perimeter, and the manifest becomes the complete record of what context existed for a given answer, which is what an auditor asks for. What changes across the postures is where the window goes and who can read it; what does not change is the assembler, whose budget contract and sufficiency check run identically in all three, and whose manifest is the audit record in each.

### The cost line

The unit economic of this chapter is tokens admitted per task, and it is dominated by one lever: the budget you defend against the model's advertised limit, because on the frontier track spend is token volume times price and the assembled window is the token volume. The reference run makes the lever concrete: cutting a bloated window back to its sufficient set, the exact move of incident one, removed a large fraction of the admitted tokens with no loss of sufficiency, because the removed tokens were distractors that carried no answer, and the bill fell in proportion. Every number in this line is derived from the harness, so when the cost question comes, the answer is a dated file in the runs directory showing tokens admitted and sufficiency per class, which is a stronger answer than a token count with no sufficiency beside it, because a low token count that answers nothing is not a saving.

### The sovereignty angle

The obligation this chapter touches is created by assembly itself: the window aggregates sources that individually sat behind different access controls, a retrieved document under one permission, a memory under another, a tool result under a third, and concatenating them into one context can assemble a payload no single user was cleared to see, then send it, in the managed posture, outside the perimeter. The manifest is the control: because every admit is recorded with its source, the assembled window carries its own provenance, and an access policy can refuse to assemble across a boundary before the window is ever built, the assembler side of the retrieval as exfiltration failure that Chapter 17 red teams in full. The specific access rules, retention terms, and the regulatory contexts that force the air gapped posture live in the repository's binding tables with a last verified stamp, never in print, because policies and regulations age faster than the assembly physics this chapter taught.

You now own the full pattern this chapter promised, from the five sources competing for one budgeted window to a sufficiency verdict measured by answerability to a decay curve that tells you how many unverified hops your task can survive, and everything you own is summarized below before Chapter 5 turns from the context you assemble to the interface you send it through, the API layer as a contract that can change under you without warning.

## Summary

In this chapter, we retired prompt engineering into context engineering by making the assembled window, not the prompt, the object you build. We architected a context assembler as a single budgeted gate over five competing sources, instructions, retrieved knowledge, tools, memory, and the user turn, and we extracted the invariants that outlast every model and retriever: that the window is a budget and not a capacity, that position is signal and the middle is the weak shelf, that relevance is not sufficiency, that unverified chains decay geometrically by the Probability Decay Theorem, and that context is refreshed at call time while weights are not.

We then ran the book's method on the assembler, and for the first time on the method itself. We encoded the requirement as a semantic blueprint whose acceptance clause refuses a build that measures similarity in place of answerability, generated the assembler from that blueprint, and graded it with a harness that reports sufficiency per class, holds the token budget, and measures the decay. We ran two experiments that turned the invariants into curves: the over stuffing sweep, where accuracy fell as relevant padding rose past the sufficiency knee, and the decay probe, where a chain of individually strong steps crossed the coin toss line between the sixth and seventh hop. The acceptance criteria AC1 through AC5 turned the run into evidence, the sufficiency check chief among them, and four checks, context_sufficiency, budget_adherence, position_robustness, and decay_curve, were exported to the evaluation spine that Chapter 12 will assemble. The failure catalog wired six context failures to the blueprint clauses that forbid them, from the confident wrong answer to the pipeline that passes every step and fails end to end, and the production note placed the assembled window across the managed, self hosted, and air gapped postures, with tokens admitted per task as the cost lever and the manifest as the sovereignty control.

You now hold the triple artifact this book delivers in every chapter: a blueprint you can paste into any copilot, a dated reference assembler you are free to discard, and a harness whose sufficiency and decay verdicts outlive both. This chapter decided what the model thinks over; Chapter 5 turns to the interface that carries it, the API layer as a contract, where the same discipline of holding a boundary and grading what crosses it moves from the context window to the request itself.

## Questions

- Is the context window best treated as a fixed budget to allocate rather than a capacity to fill?
- Does a model attend to the middle of a long context as strongly as to its edges?
- Is a high retrieval similarity score sufficient proof that a context can answer the task?
- Does a chain of four steps, each correct nine times in ten, remain correct nine times in ten end to end?
- Can adding relevant but unnecessary context lower a model's accuracy even when the needed fact is still present?
- Should context sufficiency be measured by a verifier answering from the context rather than by a similarity score?
- Does the Probability Decay Theorem imply that a verification gate becomes mandatory past a few unverified hops?
- Is knowledge in the model's weights refreshed at call time the way knowledge in the context window is?
- In the managed posture, is the assembled window a data egress surface that crosses your perimeter?
- Does a manifest of what was admitted and dropped serve as an audit record for the assembled context?

Answers are in the Chapter04 folder of the repository.

## References

- Liu, N. F., et al., Lost in the Middle: How Language Models Use Long Contexts, arXiv:2307.03172 (2023). The position invariant this chapter's placement policy and position robustness metric are built on.
- Lewis, P., et al., Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks, arXiv:2005.11401 (2020). The retrieved knowledge stream the assembler admits and measures for sufficiency.
- Shi, F., et al., Large Language Models Can Be Easily Distracted by Irrelevant Context, arXiv:2302.00093 (2023). The distraction effect the over stuffing sweep reproduces to the right of the sufficiency knee.
- The repository file Chapter04/registry.md. All perishable bindings cited here, verifier and second platform model identifiers, window sizes, and per token prices, with their last verified stamps.

## Further reading

- Chapter 5 of this book, The API Layer as Contract. Where the assembled window becomes a request and the interface carrying it is held to a contract that detects provider drift.
- Chapter 6 of this book, RAG: The Retrieval Contract. Where the retrieved knowledge stream this assembler admits is produced, ranked, and held to its own groundedness contract.
- Chapter 9 of this book, Memory and State. Where the memory stream this assembler budgets is built as tiers, and where memory poisoning becomes an attack on the context.
- Chapter 12 of this book, Evaluation and Observability. Where context_sufficiency, budget_adherence, position_robustness, and decay_curve join the portable spine.
- Context Engineering for Multi-Agent Systems. The depth companion for the case this chapter only opens: several agents each assembling and passing context, where the Probability Decay Theorem compounds across the whole system and the verification gate becomes an inter agent contract.
