
# System Architecture

## Secure REST-to-SOAP Integration

```mermaid
flowchart TD
    P1[Partner 1]
    P2[Partner 2]
    P3[Partner 3]
    P4[Partner 4]
    P5[Partner 5]

    P1 & P2 & P3 & P4 & P5 <-->|REST / JSON| G

    subgraph Docker["Docker Integration Network"]

        subgraph Gateway["API Gateway - FastAPI"]
            G[API Endpoint]
            A[API Key Authentication]
            R[Rate Limiting]
            V[Input Validation]
            T[REST-SOAP Transformation]
            E[Error Handling]
            L[Structured Logging]

            G --> A --> R --> V --> T
            T -.-> E
            G -.-> L
        end

        T <-->|SOAP / XML| S

        subgraph Backend["Legacy SOAP Backend"]
            S[SOAP Service - Port 8001]
            S --> D[Synthetic Citizen Records]
        end
    end

    style Gateway fill:#E8F0FE,stroke:#4285F4,color:#111827
    style Backend fill:#FEF3C7,stroke:#D97706,color:#111827
    style Docker fill:#F3F4F6,stroke:#64748B,color:#111827
```

## Architecture Overview

- Five external partners with individual API keys.
- REST API Gateway exposed locally on port 8000.
- Rate limit of five requests per minute per partner.
- JSON-to-SOAP and SOAP-to-JSON transformation.
- Private Docker networking for the legacy backend.
- Structured logging and unique request identifiers.
- Error handling for backend failures and timeouts.
- Synthetic citizen records for demonstration purposes.

## Design Limitations

This project is a local Proof of Concept.

The rate limiter uses in-memory storage.
HTTPS, distributed rate limiting, centralized monitoring,
and production deployment through Google Cloud Apigee
are recommended future improvements.
