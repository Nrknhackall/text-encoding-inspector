# text-encoding-inspector

Inspect encoding, BOM, newline counts, control characters, and whether a file can be strictly decoded without printing file contents.

```powershell
py .\text_encoding_inspector.py C:\logs\server.log
py .\text_encoding_inspector.py C:\data\export.txt --encoding cp1252 --format json
```

Auto mode recognizes UTF-8/16/32 byte-order marks and otherwise validates as UTF-8. It does not guess a legacy code page; pass `--encoding` when needed. The scan streams decoded text and reports metadata only. Invalid byte sequences produce a partial report; NUL or a high control-character ratio marks the file as binary-suspect. No conversion or modification is performed.

Requires Python 3.10+; uses the standard library.

Test with:

```powershell
py -m unittest discover -s tests -v
```

MIT License. See [LICENSE](LICENSE).
