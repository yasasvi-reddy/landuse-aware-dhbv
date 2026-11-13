# Land-Use-Aware δHBV: Dynamic Land-Use History in Differentiable Hydrologic Modeling

## Summary

This project extends the differentiable hydrology model δHBV to take dynamic land-use history as input, instead of treating land use as a static catchment attribute. The core question is whether feeding δHBV annual land-use history (from Annual NLCD) through its existing LSTM parameterization network improves streamflow prediction compared with the standard static land-use attributes. A follow-up question is whether explicit land-use lag features (3-year change magnitude and time since the last major transition) improve prediction further, beyond what the LSTM's recurrence learns by itself. Three models are compared on a set of 6–10 GAGES-II catchments, chosen with hydrological connectivity in mind: Model A (static baseline), Model B (dynamic annual land use), and Model C (dynamic land use plus lag features). The study is a multi-catchment temporal case study, not a claim that the results generalize.

## Repository structure

```
data/raw/          Untouched downloaded data (GAGES-II, NLCD, Daymet, NWIS)
data/processed/    Cleaned, aligned per-catchment datasets
preprocessing/     Scripts: NLCD aggregation, Hamon PET, land-use lag features
models/            HBV + LSTM parameterization network code
experiments/       Training/eval scripts and run outputs for Models A, B, C
docs/              Roadmap, design notes, method writeups
```

## Roadmap

- [ ] **Phase 0: Architecture and code foundation**
  Inspect the actual δHBV code (dPLHBVrelease first, dMG as the actively-maintained alternative) before writing anything new: confirm what the parameterization network's forward pass actually looks like, how static attributes and dynamic forcing are concatenated, and whether it runs at all on CPU/MPS with a short synthetic smoke test. Decision point here: if neither repo runs cleanly within a tight, fixed time box, stop trying and commit to the hand-rolled HBV + LSTM implementation instead. Don't let this phase expand to fill available time. *Milestone:* a forward-and-backward pass completes on dummy data, on your machine, using whichever path you commit to.

- [ ] **Phase 1: Catchment screening and data acquisition**
  Build the automated screening script against GAGES-II: checks overlapping record completeness across USGS NWIS streamflow, Daymet forcing, and Annual NLCD for each candidate catchment, and flags which candidates are hydrologically connected or nested (shared river network, upstream/downstream relationships) using GAGES-II/NHD metadata. *Milestone:* a ranked shortlist of candidates with completeness and connectivity flagged, not just a flat list. *Second milestone:* 6–10 catchments selected, preferring connected ones where data quality allows, explicitly documenting why any were dropped rather than silently discarding them.

- [ ] **Phase 2: Preprocessing pipeline**
  Build the Annual NLCD class-to-functional-category aggregation (impervious/urban, agriculture, forest, wetland-water) as a fixed, predefined mapping, not decided ad hoc while coding. Derive PET via Hamon's equation from Daymet temperature. Compute the two land-use history features: 3-year change magnitude and time-since-major-transition, alongside the raw annual percentages. Structure every input as separate, named blocks (static attributes, daily weather, dynamic land-use, land-use lag features) rather than one flattened tensor, specifically so a future spatial-embedding block can be appended later without restructuring anything. *Milestone:* one fully preprocessed, aligned dataset per selected catchment, inspectable and sanity-checked by eye (plot the raw land-use percentages and derived features for at least one catchment and confirm they look physically reasonable) before any model sees it.

- [ ] **Phase 3: Baseline model (Model A)**
  Implement and train the original, static-land-use δHBV exactly as the published formulation describes, before touching any land-use dynamism. This is the control against everything else. *Milestone:* Model A trains to convergence on the selected catchments and produces NSE/KGE/RMSE in a plausible range for a conceptual hydrologic model. It doesn't need to be state-of-the-art, but it must not be obviously broken.

- [ ] **Phase 4: Dynamic land-use model (Model B)**
  Extend Model A's existing LSTM to additionally accept the raw annual land-use percentages (forward-filled to daily resolution) as dynamic inputs, with no architectural change beyond input width. *Milestone:* Model B trains and produces metrics; the direct, apples-to-apples comparison against Model A is the first real scientific result.

- [ ] **Phase 5: Lag-feature model (Model C)**
  Add the 3-year-change and time-since-transition features to Model B's dynamic land-use block. *Milestone:* Model C trains and is compared directly against Model B, isolating whether explicit lag representation adds anything beyond what the recurrence already picks up on its own.

- [ ] **Phase 6: Evaluation and interpretation**
  Run the full evaluation protocol across all three models: per-catchment metrics (not just averaged), a held-out period specifically chosen to include documented land-use change where available, train-vs-test gap reporting to surface overfitting honestly, and the mechanistic check: plotting each model's dynamic parameter trajectories against known land-use change events for at least one catchment to see whether the model's internal behavior actually tracks the real-world event. *Milestone:* a results table (A vs. B vs. C, per catchment) and at least one parameter-trajectory plot you'd be comfortable presenting.

- [ ] **Phase 7: Documentation and write-up**
  Update the Method section with the finalized Model A/B/C design, the modular input-block structure, the catchment connectivity rationale, the legacy-effect citation motivating the lag features, and the explicit qualification that this is a multi-catchment temporal case study, not a generalization claim. Only this phase touches the actual submission document, and only when explicitly requested.

- [ ] **Phase 8: Deferred: GNN groundwork (not part of the current commitment)**
  Stays out of scope for now. The only thing earlier phases need to preserve for this is already built in: modular input blocks, and a catchment shortlist annotated with connectivity. When and if this work resumes, it starts from a catchment-level graph (whole catchments as nodes), not sub-basin delineation.
