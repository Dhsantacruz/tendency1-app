name: Build Android APK

# Builds the APK in GitHub's cloud (Ubuntu runner) so you don't need
# Linux/WSL locally. Trigger it manually from the "Actions" tab, or it
# runs automatically on every push to main.

on:
  workflow_dispatch:
  push:
    branches: [ main ]

jobs:
  build:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Build APK with buildozer
        uses: ArtemSBulgakov/buildozer-action@v1
        id: buildozer
        with:
          command: buildozer android debug
          buildozer_version: stable

      - name: Upload APK artifact
        uses: actions/upload-artifact@v4
        with:
          name: tendency-debug-apk
          path: ${{ steps.buildozer.outputs.filename }}
