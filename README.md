# kore-samgov-mcp
SAM.gov MCP server for Kore Logistics (FastMCP, streamable-http).
- MCP endpoint: `https://<railway-domain>/mcp` (NOT /sse)
- Start: `uvicorn server:app --host 0.0.0.0 --port $PORT`
- Required Railway variable: `SAM_GOV_API_KEY` (SAM_API_KEY also accepted; value in ~/.kore/govdata.env)
