---
name: sub2api-imagegen
description: Generate or edit images through a configured Sub2API gateway. Use for Sub2API text-to-image, reference-image editing, replacing backgrounds, or masked edits. Defaults to GPT Image 2.6 Sunburst and automatic sizing.
---

# Sub2API Image Generation and Editing

- Run the bundled `scripts/generate.py` from the skill directory by absolute path, with the working directory set to the user's project. Prefer the installed runtime at `~/.sub2api-imagegen/venv/bin/python` on macOS or `%USERPROFILE%\.sub2api-imagegen\venv\Scripts\python.exe` on Windows. For a manual installation, use a compatible system Python.
- Pass the prompt using `--prompt` or `--prompt-file`. For edits, add `--image PATH` for the original image and repeat it for additional references. Explain in the prompt what to change and what to preserve. For masked edits, also pass `--mask PATH`, an existing PNG mask for the first reference image with transparent areas indicating where to edit. Verify the target gateway supports masked edits.
- Use `auto` when the user leaves composition open. Pass `--size WIDTHxHEIGHT` for an explicit aspect ratio or dimensions. Use `--model` or `SUB2API_IMAGE_MODEL` for a gateway-specific model alias. Outputs default to `outputs/` in the project. Use `--output-dir` when requested.
- Use the locally configured gateway and system credential stored by the installer. `SUB2API_BASE_URL` or `--base-url` can override the gateway, and `SUB2API_API_KEY` can override the Key. For interactive terminal use, `--ask-key` prompts without echo. Keep credentials out of chat and project files.
- Report the saved path and PNG pixel dimensions, or the returned image URL. Report a gateway error directly. For `401`, check the client Key. For `403` from the image permission check, inspect the group bound to the Key. For a timeout, check usage logs before resubmitting.
