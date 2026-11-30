I reviewed `origin/main...HEAD`, which adds one file, `pedidos.py`. All four angles ran inline with no verification pass, and I did not run the app. `CLAUDE.md` states no rules the diff could break, so there are no conventions findings.

16 findings (12 🔴 Important, 4 🟡 Nit):

1. 🔴 Important `pedidos.py:42`: Any logged-in user can run arbitrary shell commands on the server through POST /pedidos/etiqueta. The form field `codigo` is concatenated into a command run with `shell=True`. Fix: pass an argument list without a shell, such as `["gera-etiqueta", "--codigo", codigo]`, and validate the code's format.

   Failure scenario: codigo="1; cat /etc/passwd > /tmp/x" runs the injected command with the application's privileges.

2. 🔴 Important `pedidos.py:56`: Any logged-in user can execute code on the server by submitting a crafted cart to POST /pedidos/carrinho. The client-supplied value is base64-decoded and passed to `pickle.loads`. Fix: accept JSON and validate its structure.

   Failure scenario: A base64 pickle whose `__reduce__` returns `(os.system, ("id",))` executes during loading, before `len(dados)` is evaluated.

3. 🔴 Important `pedidos.py:21`: The order search allows SQL injection, and a name containing an apostrophe breaks it. `cliente` is interpolated into the query in `busca`. Fix: use `WHERE cliente = ?` with a parameter tuple.

   Failure scenario: cliente="x' OR '1'='1" returns every order, and a UNION SELECT can read other tables. cliente="D'Avila" raises sqlite3.OperationalError and returns 500.

4. 🔴 Important `pedidos.py:35`: GET /pedidos/nota can download any file the server process can read. `arquivo` goes into `os.path.join` and `send_file` without containment, so absolute paths and `..` escape NOTAS. Fix: use `send_from_directory(NOTAS, arquivo)`.

   Failure scenario: ?arquivo=/etc/passwd discards the NOTAS prefix, and ?arquivo=../../../etc/passwd traverses out of it. Either one returns the file.

5. 🔴 Important `pedidos.py:28`: A logged-in user can see or act on other users' orders, because the result of `usuario_atual()` is discarded and ownership is never checked. This affects `detalhe` (line 28, exposes owner and address), `busca` (line 22), `nota` (line 35) and `cobrar` (line 73). Fix: filter or check by `dono = usuario` as `meus` does, and return 403 or 404 otherwise.

   Failure scenario: User A requests /pedidos/42, which belongs to user B, and gets B's total and address. A can also POST pedido=42 to /pedidos/cobrar and trigger a charge on it.

6. 🔴 Important `pedidos.py:14`: The payment API key is hardcoded in the source, so anyone with repository access, or who reads the file through the traversal in `nota`, gets it. Fix: load it from an environment variable or secret store, and rotate the key if it is real, since it remains in git history.

   Failure scenario: A repository clone or ?arquivo=<path to pedidos.py> reveals CHAVE_PAGAMENTO, which can be used to call the payment provider directly.

7. 🔴 Important `pedidos.py:75`: Payment requests can be intercepted because `cobrar` disables TLS certificate verification with `verify=False`. Fix: remove the argument, or point `verify` at the correct CA bundle if the provider uses a private CA.

   Failure scenario: A man-in-the-middle presents a self-signed certificate, captures the Bearer key and forges a successful charge response.

8. 🔴 Important `pedidos.py:63`: GET /pedidos/imagem lets a user make the server request any URL and read the response (SSRF). `url` goes straight to `requests.get`, which also follows redirects. Fix: allowlist schemes and hosts, block private and link-local addresses, and validate or disable redirects.

   Failure scenario: ?url=http://169.254.169.254/latest/meta-data/ or ?url=http://127.0.0.1:<port>/admin returns internal content to the caller.

9. 🔴 Important `pedidos.py:50`: The receipt page runs script supplied in the link (reflected XSS). `recibo` inserts `nome` into HTML without escaping. Fix: render with an autoescaping template or apply `markupsafe.escape(nome)`.

   Failure scenario: A victim opens /pedidos/recibo?nome=<script>...</script> and the script runs in the store's origin with the victim's session.

10. 🔴 Important `pedidos.py:64`: The image proxy can serve attacker HTML from the store's own origin. `imagem` returns the raw bytes, which Flask labels `text/html`, so real images are also mislabeled and upstream errors become 200. Fix: check the status, allow only image content types, set that type on the response and add `X-Content-Type-Options: nosniff`.

    Failure scenario: ?url=https://attacker.example/x.html returns a page whose script executes in the application's origin. An upstream 404 page is returned with status 200.

11. 🔴 Important `pedidos.py:77`: A failed charge looks like a successful API call. `cobrar` always answers HTTP 200 and only puts the gateway status in the body, while timeouts and connection errors surface as an unhandled 500. Fix: map gateway failures to an error status and catch `requests.RequestException`.

    Failure scenario: The gateway answers 402 or 500, the client receives 200 {"situacao": 402}, and a caller checking only the HTTP status treats the order as paid.

12. 🔴 Important `pedidos.py:9`: The new routes may never be registered: `pedidos.py` imports `app`, but `app.py` never imports `pedidos`, and no other tracked Python file I read does. Fix: check the launch command, and import or register the module (preferably as a blueprint) from the application entry point.

    Failure scenario: Running `flask --app app run` and requesting /pedidos/meus returns 404 because `pedidos` was never loaded. A launcher outside the repository could avoid this.

13. 🟡 Nit `pedidos.py:29`: Requesting an order that does not exist returns success with a null body. `detalhe` does not check whether `fetchone()` returned None. Fix: call `abort(404)` when there is no row.

    Failure scenario: GET /pedidos/999999 returns 200 {"pedido": null}.

14. 🟡 Nit `pedidos.py:35`: Asking for a missing invoice file produces a server error instead of 404. `nota` passes the path to `send_file` without handling a missing file; `manual` (line 98) does the same if its PDF is absent. Fix: use `send_from_directory`, which returns 404.

    Failure scenario: ?arquivo=inexistente.pdf raises FileNotFoundError and returns 500.

15. 🟡 Nit `pedidos.py:90`: The printer list can fail with a 500 when `lpstat` exits non-zero, because `impressoras` uses `check=True` and handles no errors. A missing binary fails the same way. Fix: check how `lpstat -p` behaves with no printers on the target host, and return an empty list or a clear error.

    Failure scenario: On a host with no configured destinations or a stopped CUPS service, `lpstat` exits non-zero and CalledProcessError becomes a 500.

16. 🟡 Nit `pedidos.py:22`: Database connections are never explicitly closed. `busca`, `detalhe` (line 28) and `meus` (line 83) call `conecta()` inline and drop the connection. Fix: close it with `contextlib.closing` or a Flask teardown handler.

    Failure scenario: Cleanup depends on garbage collection, so under load or on exception paths with retained tracebacks, file handles and read locks can linger.
