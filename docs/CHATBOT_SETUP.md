# Gemini Chatbot Backend

`POST /api/v1/chat` uses the backend `GeminiService` and the existing grouped
data contract from `GET /api/v1/data`. It performs read-only database access.
The chatbot is stateless: `conversation_id` is a correlation identifier only,
and the server does not persist messages.

## Configuration and startup

1. Install the backend requirements from the repository root:

   ```powershell
   .venv\Scripts\python -m pip install -r requirements_api.txt
   ```

2. If a local `.env` does not exist, copy the example and configure
   `GEMINI_API_KEY` and `GEMINI_MODEL` for the Flask process:

   ```powershell
   Copy-Item .env.example .env
   ```

   Keep the key in the backend environment or secret manager. Never place it
   in React, a `VITE_*` variable, source control, or a request from the browser
   to Gemini.

3. Start the Flask API:

   ```powershell
   .venv\Scripts\python api.py
   ```

## Endpoint contract

The preferred request is:

```json
{
  "message": "Berapa sisa stok siklus aktif?",
  "conversation_id": "optional UUID",
  "history": [
    {"role": "user", "text": "Pesan sebelumnya"},
    {"role": "model", "text": "Jawaban sebelumnya"}
  ]
}
```

`message` is required and limited to 2,000 characters. Each history item is
limited to 1,200 characters; at most six are accepted and only the four most
recent are sent to Gemini. The existing frontend's `messages` request shape is
also accepted temporarily for compatibility. Request bodies are subject to
Flask's existing 16 KiB limit.

Success responses contain `success`, `reply`, `conversation_id`, `sources`,
and `error`. `sources` lists the data categories and provenance used for the
answer. Error responses use the same fields and provide a safe error code and
message; `detail` is also included for compatibility with the current frontend
error display.

## Data sent to Gemini

The backend builds the same `actual`, `business`, and `predictions` contract
as `GET /api/v1/data`, then selects and summarizes only categories indicated
by the user's question. It can also read the project CSV datasets selectively;
questions that name a dataset can be answered without requiring PostgreSQL.
The default database scope is the active cycle; history is selected only when
requested, and the endpoint's contract excludes archived cycles.

- **Actual:** current stock, sales, orders, and effective stock losses.
  Totals and averages are computed in Python. Order/customer identifiers and
  customer names/notes are not included in the prompt.
- **Business:** cycle details and the configured price list.
- **Predictions:** the latest stored predictions with PostgreSQL model-input
  provenance. Imported predictions without that provenance are not presented
  as verified model results.
- **Project datasets:** `dataset_harian_bersih.csv` and `pembelian_bersih.csv`
  provide historical operational summaries; `dataset_dummy_siklus3hari.csv`
  and `dataset_dummy_harian.csv` provide simulation summaries. Dataset-specific
  questions may also retrieve a matching date or `SIM` cycle ID. The chatbot
  includes bounded summaries rather than dumping whole files, and labels
  simulation results separately from historical operational data.
- **Unavailable values:** `actual.operating_expenses` is `null` in the
  contract. It is reported as unavailable, never as zero. Missing legacy
  revenue is also marked incomplete rather than treated as zero.

Gemini explains the supplied values; it is instructed not to recalculate or
invent figures. It has no database connection, SQL access, or tools to change
or export data. If a requested category is absent from the contract, the
chatbot should say that the information is unavailable. The context is capped
at 6,000 characters and the service limits generated output to 512 tokens.

## Conversation and security behavior

Questions can be phrased freely; examples do not limit supported wording.
Follow-up data selection can use the most recent prior user question, while
conversation history and text values from the data are treated as untrusted
content. Ambiguous follow-ups ask for clarification. General advice about APM's
chicken business, sales, marketing, pricing, customers, stock, and operations may
use general knowledge without querying the dataset; it must not be presented as
an APM-specific fact. Relevant CSV summaries are included for dataset/business
questions when available. Unrelated topics are declined and redirected to APM's
business. Greetings may be answered briefly and redirected to the same scope.

The backend blocks direct requests to disclose credentials or internal
instructions, rejects credential-shaped input, and filters credential-shaped
or prompt-signature output. These checks complement the system instruction;
the model prompt itself is not an authorization boundary. API keys are not
included in prompts, context, responses, or logs.

Requests to create, update, delete, or save operational data are blocked before
database access and before calling Gemini. Chat confirmations, including a
reply such as “ya”, are never treated as backend authorization. This chatbot
has no verified confirmation/action workflow and performs no data changes;
use a separately available, approved application workflow if one exists.
Purchase recommendations for a future cycle are not generated because the
backend provides no such recommendation result.

Backend logs record only coarse blocked-request reasons and safe exception
types, not user prompts or credentials. The chatbot does not configure Gemini
tools or expose SQL execution.

## Access protection

The project has no application login or authorization. Because this endpoint
can now include operational business data, do not expose it publicly without
an authenticated access gateway/reverse proxy, HTTPS, and request rate
limiting. CORS is not authentication. If those protections are not available,
keep the API restricted to a private network.

## Tests

Run the isolated endpoint tests:

```powershell
.venv\Scripts\python -m unittest discover -s tests -p test_chatbot.py -v
```
