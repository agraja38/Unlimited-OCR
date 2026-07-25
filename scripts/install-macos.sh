#!/bin/bash
set -euo pipefail

INSTALL_DIR="${HOME}/Applications/Unlimited-OCR-Web"
REPOSITORY="https://github.com/agraja38/Unlimited-OCR.git"

if ! command -v git >/dev/null 2>&1; then
  echo "Git is required. Install the Xcode Command Line Tools with: xcode-select --install"
  exit 1
fi

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi

UV_BIN="$(command -v uv 2>/dev/null || true)"
if [[ -z "${UV_BIN}" && -x "${HOME}/.local/bin/uv" ]]; then
  UV_BIN="${HOME}/.local/bin/uv"
fi
if [[ -z "${UV_BIN}" ]]; then
  echo "uv was installed but could not be found. Open a new terminal and run this installer again."
  exit 1
fi

mkdir -p "$(dirname "${INSTALL_DIR}")"
if [[ -d "${INSTALL_DIR}/.git" ]]; then
  git -C "${INSTALL_DIR}" pull --ff-only
else
  git clone "${REPOSITORY}" "${INSTALL_DIR}"
fi

"${UV_BIN}" venv --python 3.12 "${INSTALL_DIR}/.venv"
"${UV_BIN}" pip install --python "${INSTALL_DIR}/.venv/bin/python" -e "${INSTALL_DIR}"
chmod +x "${INSTALL_DIR}/run-web.sh" "${INSTALL_DIR}/run-web.command"

DESKTOP_DIR="${HOME}/Desktop"
if [[ -d "${DESKTOP_DIR}" ]]; then
  cp "${INSTALL_DIR}/Unlimited-OCR.html" "${DESKTOP_DIR}/Unlimited-OCR.html"
  APP_BUNDLE="${DESKTOP_DIR}/Unlimited OCR.app"
  ditto "${INSTALL_DIR}/desktop/macos/Unlimited OCR.app" "${APP_BUNDLE}"
  mkdir -p "${APP_BUNDLE}/Contents/Resources"
  cp "${INSTALL_DIR}/assets/Unlimited-OCR.icns" \
    "${APP_BUNDLE}/Contents/Resources/Unlimited-OCR.icns"
  chmod +x "${APP_BUNDLE}/Contents/MacOS/Unlimited OCR"
  touch "${APP_BUNDLE}"
fi

echo
echo "Installed Unlimited OCR Web."
echo "Double-click ${INSTALL_DIR}/run-web.command to start it."
if [[ -d "${DESKTOP_DIR}" ]]; then
  echo "Double-click ${DESKTOP_DIR}/Unlimited OCR.app to start the service and open the app."
fi
