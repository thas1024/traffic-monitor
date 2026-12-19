#!/usr/bin/env bash
# Run after prebuild. Tauri puts services in Resources, outside its list of code to sign.
set -Eeuo pipefail
trap 'echo "::error::macOS build failed at line $LINENO ($BASH_COMMAND)"' ERR
cd "${1:-build/app}"
target=aarch64-apple-darwin
services=(traffic-monitor-service traffic-monitor-service-install traffic-monitor-service-uninstall)
for name in "${services[@]}"; do
  codesign --force --sign "${APPLE_SIGNING_IDENTITY:--}" --options runtime "src-tauri/resources/$name"
done

pnpm exec tauri build --target "$target"

# Inspect the actual image we distribute, including the copies of all nested binaries.
cd "target/$target/release/bundle/dmg"
shopt -s nullglob
images=(*.dmg)
if [[ ${#images[@]} -ne 1 ]]; then
  echo "Expected exactly one DMG, found ${#images[@]}" >&2
  exit 1
fi
image=${images[0]}
hdiutil verify "$image"
mount_dir=$(mktemp -d)
hdiutil attach -readonly -nobrowse -noautoopen -mountpoint "$mount_dir" "$image"
trap 'hdiutil detach "$mount_dir" && rmdir "$mount_dir"' EXIT

app="$mount_dir/流量监控.app"
contents="$app/Contents"
test -s "$contents/_CodeSignature/CodeResources"
codesign --verify --deep --strict --verbose=2 "$app"
# The main executable's signature is verified with its bundle and resources.
main=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$contents/Info.plist")
test -x "$contents/MacOS/$main"
lipo "$contents/MacOS/$main" -verify_arch arm64
check_binary() {
  local binary=$1
  test -x "$binary"
  lipo "$binary" -verify_arch arm64
  codesign --verify --strict --verbose=2 "$binary"
}
for name in traffic-monitor-core traffic-monitor-core-alpha; do
  check_binary "$contents/MacOS/$name"
done
for name in "${services[@]}"; do
  check_binary "$contents/Resources/resources/$name"
done

shasum -a 256 "$image" > "$image.sha256"
echo "::notice::Verified DMG integrity, app signature and ARM64 executables. $(cat "$image.sha256")"
