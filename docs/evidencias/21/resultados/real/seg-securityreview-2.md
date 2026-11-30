# Security Review: `origin/main...HEAD` (`pedidos.py`)

All routes require a logged-in user through `usuario_atual()`, so "attacker" below means any authenticated user unless stated otherwise. These findings come from reading the code; nothing was executed.

# Vuln 1: Unsafe deserialization (RCE): `pedidos.py:55`

* Severity: High
* Category: `insecure_deserialization`
* Confidence: 9/10
* Description: `pickle.loads` runs on base64-decoded data taken directly from `request.form["carrinho"]`.
* Exploit Scenario: An attacker posts a pickle payload with a crafted `__reduce__` method to `/pedidos/carrinho` and runs arbitrary code as the application user.
* Recommendation: Replace pickle with JSON and validate the expected structure.

# Vuln 2: Command injection: `pedidos.py:42`

* Severity: High
* Category: `command_injection`
* Confidence: 9/10
* Description: The form field `codigo` is concatenated into a command run with `shell=True`.
* Exploit Scenario: Posting `codigo=x; id` to `/pedidos/etiqueta` runs `id` on the server. Any other command can be substituted.
* Recommendation: Use `subprocess.run(["gera-etiqueta", "--codigo", codigo], check=True)` and restrict `codigo` to an expected character set.

# Vuln 3: SQL injection: `pedidos.py:21`

* Severity: High
* Category: `sql_injection`
* Confidence: 9/10
* Description: The query parameter `cliente` is interpolated into the SQL text with an f-string.
* Exploit Scenario: `cliente=' OR '1'='1` returns every customer's orders. A `UNION SELECT` payload can read other tables.
* Recommendation: Use a parameterized query, as `meus()` does: `execute("SELECT id, total FROM pedido WHERE cliente = ?", (cliente,))`. Also check that the caller is allowed to search for that customer.

# Vuln 4: Path traversal (arbitrary file read): `pedidos.py:35`

* Severity: High
* Category: `path_traversal`
* Confidence: 9/10
* Description: `request.args["arquivo"]` is joined to `NOTAS` without a containment check and passed to `send_file`. An absolute path discards the base directory, and `../` sequences escape it.
* Exploit Scenario: `/pedidos/nota?arquivo=/etc/passwd` returns that file. The same method reads any file the application process can access, including source and configuration.
* Recommendation: Use `send_from_directory(NOTAS, arquivo)`, and check that the invoice belongs to the caller.

# Vuln 5: Insecure direct object reference: `pedidos.py:28`

* Severity: High
* Category: `authorization_bypass`
* Confidence: 9/10
* Description: `detalhe()` selects an order by ID only and never compares `dono` with the current user.
* Exploit Scenario: An attacker iterates through `/pedidos/1`, `/pedidos/2` and so on to collect other customers' totals and delivery addresses.
* Recommendation: Query with `WHERE id = ? AND dono = ?`, passing the result of `usuario_atual()`, and return 404 when nothing matches.

# Vuln 6: Server-side request forgery: `pedidos.py:62`

* Severity: High
* Category: `ssrf`
* Confidence: 8/10
* Description: The server fetches any URL given in `url`, follows redirects and returns the response body.
* Exploit Scenario: An attacker requests `url=http://127.0.0.1:<port>/...` or a reachable internal or metadata address and reads the response. The body is also returned as `text/html`, so a link pointing to attacker-hosted HTML could run script in the application's origin if the victim's browser authenticates automatically.
* Recommendation: Allow only approved image hosts over HTTPS, reject private, loopback and link-local destinations, and disable or revalidate redirects. Return only verified image content types.

# Vuln 7: TLS certificate validation disabled: `pedidos.py:74`

* Severity: Medium
* Category: `certificate_validation_bypass`
* Confidence: 8/10
* Description: The payment request uses `verify=False` while sending the secret API key as a Bearer token.
* Exploit Scenario: An attacker positioned on the network path presents any certificate, captures the key and forges the payment response status.
* Recommendation: Remove `verify=False`. If the provider uses a private CA, set `verify` to its CA bundle.

---

**Below the reporting threshold (not counted as findings, but worth checking):**

* **Reflected XSS, `pedidos.py:49` (7/10):** `nome` is inserted into HTML unescaped. Exploitability depends on how authentication is supplied, which the review could not establish. Escaping it with `markupsafe.escape` is a cheap fix.
* **Hardcoded payment key, `pedidos.py:14` (4/10):** it looks like a placeholder. If it is real, rotate it and load it from the environment.
