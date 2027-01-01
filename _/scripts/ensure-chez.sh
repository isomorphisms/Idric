#!/bin/sh
set -eu

script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo_root=$(CDPATH='' cd -- "$script_dir/.." && pwd)

chez_version=10.4.1
archive_name="csv${chez_version}.tar.gz"
archive_url="https://github.com/cisco/ChezScheme/releases/download/v${chez_version}/${archive_name}"
archive_sha256="2e74952db7bc177f0c3602e2217a341ba677d733eec4cd7726418c3a4e1ef308"

toolchain_dir=${EDRIC_TOOLCHAIN_DIR:-"$repo_root/.tools"}
cache_dir="$toolchain_dir/cache"
source_dir="$toolchain_dir/src/ChezScheme-${chez_version}"
build_dir="$toolchain_dir/build/ChezScheme-${chez_version}"
prefix="$toolchain_dir/chez-${chez_version}"
bin_dir="$toolchain_dir/bin"
scheme_link="$bin_dir/scheme"
make_command=${MAKE:-make}

fail() {
    printf 'ensure-chez: %s\n' "$*" >&2
    exit 1
}

scheme_is_threaded() {
    candidate=$1
    [ -x "$candidate" ] || return 1
    result=$(printf '%s\n' '(display (list (scheme-version) (threaded?) (machine-type)))' |
        "$candidate" --quiet 2>/dev/null) || return 1
    case "$result" in
        "(Chez Scheme Version $chez_version #t "*) ;;
        *) return 1 ;;
    esac
    if [ "$host_system" = NetBSD ]; then
        [ "$result" = "(Chez Scheme Version $chez_version #t tpb64l)" ] || return 1
    fi
}

sha256_file() {
    if [ "$host_system" = NetBSD ]; then
        # Also available on NetBSD 9.3, where sha256(1) may be absent.
        cksum -a SHA256 -q "$1"
    elif command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{print $1}'
    elif command -v sha256 >/dev/null 2>&1; then
        sha256 -q "$1"
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print $1}'
    else
        fail 'sha256sum, sha256, or shasum is required'
    fi
}

fetch_archive() {
    destination=$1
    partial="${destination}.part"
    rm -f "$partial"

    if command -v curl >/dev/null 2>&1; then
        curl --fail --location --retry 3 --output "$partial" "$archive_url"
    elif command -v wget >/dev/null 2>&1; then
        wget --tries=3 --output-document="$partial" "$archive_url"
    else
        fail 'curl or wget is required to fetch Chez Scheme'
    fi

    mv "$partial" "$destination"
}

host_system=$(uname -s)
if [ "$host_system" = NetBSD ]; then
    [ "$(id -u)" -ne 0 ] || fail 'use an unprivileged NetBSD account'
    [ "$(uname -m)" = amd64 ] || fail 'the NetBSD bootstrap requires amd64'
fi

if scheme_is_threaded "$scheme_link"; then
    printf '%s\n' "$scheme_link"
    exit 0
fi

mkdir -p "$cache_dir" "$toolchain_dir/src" "$toolchain_dir/build" "$bin_dir"

if [ "${CHEZ_ARCHIVE:-}" != '' ]; then
    archive=$CHEZ_ARCHIVE
    [ -f "$archive" ] || fail "CHEZ_ARCHIVE does not exist: $archive"
else
    archive="$cache_dir/$archive_name"
    [ -f "$archive" ] || fetch_archive "$archive"
fi

actual_sha256=$(sha256_file "$archive")
[ "$actual_sha256" = "$archive_sha256" ] || fail "bad SHA-256 for $archive: expected $archive_sha256, got $actual_sha256"

rm -rf "$source_dir" "$build_dir" "$prefix"
unpack_dir="$toolchain_dir/src/.ChezScheme-${chez_version}.unpack"
rm -rf "$unpack_dir"
mkdir -p "$unpack_dir" "$build_dir"
if [ "$host_system" = NetBSD ]; then
    # NetBSD tar extracts as the invoking user. Do not restore archive owners.
    tar -xzf "$archive" -C "$unpack_dir"
else
    tar --no-same-owner -xzf "$archive" -C "$unpack_dir"
fi

extracted_source=''
for candidate in "$unpack_dir"/*; do
    if [ -f "$candidate/configure" ]; then
        extracted_source=$candidate
        break
    fi
done
[ "$extracted_source" != '' ] || fail "could not find configure in $archive"
mv "$extracted_source" "$source_dir"
rm -rf "$unpack_dir"

jobs=${JOBS:-}
if [ "$jobs" = '' ]; then
    jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || true)
fi
if [ "$jobs" = '' ] && command -v sysctl >/dev/null 2>&1; then
    jobs=$(sysctl -n hw.ncpu 2>/dev/null || true)
fi
[ "$jobs" != '' ] || jobs=2

(
    cd "$build_dir"
    set -- --threads --disable-x11 --disable-curses --as-is \
        --installprefix="$prefix"
    if [ "$host_system" = NetBSD ]; then
        # Use threaded little-endian 64-bit Chez bytecode. The compiler
        # still calls its native support library through the foreign interface.
        ffi=${EDRIC_LIBFFI_PREFIX:-/usr/pkg}
        set -- "$@" --machine=tpb64l --enable-libffi \
            "CFLAGS+=-I$ffi/include" "LDFLAGS+=-L$ffi/lib -Wl,-R,$ffi/lib"
    fi
    "$source_dir/configure" "$@"
    if [ "$host_system" = NetBSD ]; then
        # Only adjust the known amd64 configuration in this private build.
        # Keep host memory protections intact. If they prevent Scheme from
        # running, the build or threaded smoke must fail.
        config=tpb64l/Mf-config
        grep -Fxq 'm=tpb64l' "$config" &&
        grep -Fxq 'flagsm=ta6nb' "$config" &&
        grep -Fxq 'enablelibffi=yes' "$config" &&
        grep -Fxq 'exePostStep=paxctl +m' "$config" ||
            fail 'unexpected threaded NetBSD/amd64 Chez configuration'
        sed 's/^exePostStep=paxctl +m$/exePostStep=:/' "$config" > "$config.new"
        grep -Fxq 'exePostStep=:' "$config.new" || fail 'could not select the default post-link step'
        mv "$config.new" "$config"
    fi
    "$make_command" -j"$jobs"
    "$make_command" install
)

installed_scheme="$prefix/bin/scheme"
scheme_is_threaded "$installed_scheme" || fail "built Scheme is missing or not threaded: $installed_scheme"
ln -sfn "../chez-${chez_version}/bin/scheme" "$scheme_link"

printf '%s\n' "$scheme_link"
