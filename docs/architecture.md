# Architecture (planned; only the skeleton exists so far)

The heavy raster work runs offline. The web app reads only small processed files,
so it does not need to hold satellite images in memory.

## Components
```mermaid
flowchart LR
  subgraph Offline pipeline
    A[acquisition] --> P[processing] --> F[features]
    F --> E[analysis]
    F --> M[models] --> V[evaluation] --> R[prediction]
    F --> H[vulnerability]
  end
  E & R & H --> O[(data/processed)]
  O --> VIS[visualisation] --> APP[Streamlit app]
```

## Data pipeline
```mermaid
flowchart TD
  S[Verified sources] --> RAW[data/raw, unchanged]
  RAW --> C[Check CRS, coverage, quality flags]
  C --> CL[Clip to study boundary]
  CL --> RS[Align resolutions, documented per layer]
  RS --> G[Summarise by grid cell and ward]
  G --> OUT[data/processed]
```
