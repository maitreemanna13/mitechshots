# Verified facts used by the phase 4 guides (checked 2026-12-27)

Facts that change often (protocol revisions, risk lists, regulation dates, cloud product names) were read from the official pages below on
2026-12-27. Re-check them before editing the guides that cite them. Anything not confirmed on an official page is left out of the guides.

## Model Context Protocol (gen_agents.py)
- Latest spec revision `2026-07-28`; previous `2025-11-25`. https://modelcontextprotocol.io/specification/latest ,
  https://modelcontextprotocol.io/specification/2026-07-28/changelog.md
- JSON-RPC 2.0; transports: stdio and Streamable HTTP (HTTP+SSE deprecated). https://modelcontextprotocol.io/specification/2026-07-28/basic/index.md
- 2026-07-28 removed the initialize handshake: every request carries its protocol version and client capabilities in `_meta`; servers MUST
  implement `server/discover`. "Legacy" = 2025-11-25 and earlier. https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning.md
- Server features: tools, resources, prompts. Client feature: elicitation; sampling, roots and logging deprecated in 2026-07-28.
  https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture.md
- Roles host / client / server; security: tools are arbitrary code execution, annotations untrusted unless from a trusted server, hosts
  must obtain explicit user consent before invoking any tool. https://modelcontextprotocol.io/specification/latest
- Python SDK 2.x renamed FastMCP to MCPServer (`mcp.server.mcpserver`); `mcp.Client` connects in-process, over stdio or Streamable HTTP
  (installed package `mcp` 2.3.0).

## Security and governance (gen_sec.py)
- OWASP Top 10 for LLM Applications 2026 (listing page): LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Excessive
  Agency, LLM04 Supply Chain, LLM05 Data and Model Poisoning, LLM06 Unbounded Consumption, LLM07 Misinformation, LLM08 Hidden Context
  Exposure, LLM09 Vector and Embedding Weaknesses, LLM10 Improper Output Handling. https://genai.owasp.org/top-10-for-llm-applications-2026/
  (2025 edition: https://genai.owasp.org/llm-top-10/)
- OWASP Top 10 for Agentic Applications 2026: ASI01 Agent Goal Hijack ... ASI10 Rogue Agents.
  https://genai.owasp.org/top-10-for-agentic-applications-2026/
- NIST AI RMF 1.0 (NIST AI 100-1, January 2023): Govern, Map, Measure, Manage. https://airc.nist.gov/airmf-resources/airmf/ ;
  Generative AI Profile NIST AI 600-1, July 2024. https://airc.nist.gov/technical-reports/ ; draft SI RMF 2.0 (NIST SP 2400-101 IPD)
  released 9 December 2026 for comment until 8 February 2027 (a draft, not final). https://www.nist.gov/itl/ai-risk-management-framework
- EU AI Act (Regulation (EU) 2024/1689): risk levels unacceptable / high / transparency / minimal; in force 1 Aug 2024; prohibitions and AI
  literacy 2 Feb 2025; GPAI obligations 2 Aug 2025; generally applicable 2 Aug 2026; AI Omnibus in force 27 Jul 2026; high-risk Annex III
  from 2 Dec 2027, Annex I from 2 Aug 2028. https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai (updated 27 Nov 2026)

## Cloud AI services (gen_ops.py)
- Amazon Bedrock (https://aws.amazon.com/bedrock/), Amazon Bedrock AgentCore (https://aws.amazon.com/bedrock/agentcore/), Bedrock
  Guardrails and Knowledge Bases (Bedrock page); Amazon SageMaker AI, formerly Amazon SageMaker, and SageMaker Unified Studio
  (https://aws.amazon.com/sagemaker/).
- Microsoft Foundry, "the enterprise AI platform to build, ground, and govern AI apps and agents at scale"; Foundry Models (incl. Azure
  OpenAI in Foundry Models), Foundry Agent Service, Foundry IQ; Azure Machine Learning. https://azure.microsoft.com/en-us/products/ai-foundry ,
  https://learn.microsoft.com/en-us/azure/foundry/
- Google Cloud: https://cloud.google.com/vertex-ai now presents "Gemini platform and APIs for enterprise builders", with Model Garden and the
  open-source Agent Development Kit. The page does not name Vertex AI or Agent Builder, so the guides avoid asserting current Google names.
- Databricks: Agent Bricks, Model Serving, AI Search (vector database), AI Gateway, Managed MLflow.
  https://www.databricks.com/product/artificial-intelligence
- Not verified (pages refused automated access): Snowflake Cortex, ISO/IEC 42001.
