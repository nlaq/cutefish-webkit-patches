# Default OFF (matches upstream fork configuration); pass --with webgl or --with webrtc in COPR to enable
%bcond_with    webgl
%bcond_with    webrtc
%bcond_with    lto
%bcond_with    debuginfo

%if %{without debuginfo}
%global debug_package %{nil}
%global _enable_debug_packages 0
%global _include_minidebuginfo 0
%global _debugsource_packages 0
%global optflags %(echo %{optflags} | sed 's/-g\\b/-g0/g; s/-grecord-gcc-switches//g')
%global build_cflags %{optflags}
%global build_cxxflags %{optflags}
%endif

%if %{without lto}
%global _lto_cflags %{nil}
%endif

%global snapdate 20261212

Name:           cutefish-webkit
Version:        2.54.2
Release:        0.2.%{snapdate}git%{?dist}
Summary:        Web engine for the Cutefish desktop
License:        BSD-2-Clause AND LGPL-2.1-only AND Apache-2.0 AND BSD-3-Clause
URL:            https://github.com/cutefishos/cutefish-webkit
Source0:        https://github.com/cutefishos/cutefish-webkit/archive/refs/heads/main.tar.gz
Patch1:         0004-cutefish-openssl4-opaque-asn1.patch
Patch2:         0005-cutefish-openssl4-opaque-asn1-ec.patch
Patch3:         0007-cutefish-bind-only-v4l-decoders.patch
Patch4:         0008-cutefish-sandbox-narrowing.patch

# Build tool dependencies
BuildRequires:  cmake
BuildRequires:  ninja-build
BuildRequires:  gcc-c++
BuildRequires:  lld
BuildRequires:  gperf
BuildRequires:  perl
BuildRequires:  python3
BuildRequires:  pkgconfig(expat)
BuildRequires:  ruby
BuildRequires:  ruby-devel
BuildRequires:  ruby-bundled-gems
BuildRequires:  ruby-default-gems
BuildRequires:  rubygem-json
BuildRequires:  rubygem-rexml
BuildRequires:  rubygem-bigdecimal
BuildRequires:  unifdef
BuildRequires:  pkgconfig


# Core & graphics dependencies
BuildRequires:  pkgconfig(glib-2.0)
BuildRequires:  pkgconfig(libcurl)
BuildRequires:  pkgconfig(openssl)
BuildRequires:  pkgconfig(libpsl)
BuildRequires:  pkgconfig(icu-uc)
BuildRequires:  pkgconfig(libxml-2.0)
BuildRequires:  pkgconfig(libxslt)
BuildRequires:  pkgconfig(sqlite3)
BuildRequires:  pkgconfig(egl)
BuildRequires:  pkgconfig(glesv2)
BuildRequires:  pkgconfig(epoxy)
BuildRequires:  pkgconfig(gbm)
BuildRequires:  pkgconfig(libdrm)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(freetype2)
BuildRequires:  pkgconfig(harfbuzz)
BuildRequires:  pkgconfig(lcms2)
BuildRequires:  pkgconfig(zlib)
BuildRequires:  pkgconfig(libjpeg)
BuildRequires:  pkgconfig(libpng)
BuildRequires:  pkgconfig(libwebp)
BuildRequires:  pkgconfig(libavif)
BuildRequires:  pkgconfig(libjxl)
BuildRequires:  pkgconfig(libwoff2dec)

# Media & Sandbox dependencies
BuildRequires:  pkgconfig(gstreamer-1.0)
BuildRequires:  pkgconfig(gstreamer-plugins-base-1.0)
BuildRequires:  pkgconfig(gstreamer-gl-1.0)
BuildRequires:  pkgconfig(libseccomp)
BuildRequires:  bubblewrap
BuildRequires:  xdg-dbus-proxy

%if %{with webrtc}
BuildRequires:  pkgconfig(nice)
BuildRequires:  pkgconfig(libpipewire-0.3)
%endif

# Runtime dependencies
Requires:       bubblewrap
Requires:       xdg-dbus-proxy
Requires:       libseccomp
Requires:       gstreamer1-plugins-base
Requires:       gstreamer1-plugins-good
Requires:       gstreamer1-plugins-bad-free

%if %{with webrtc}
Requires:       libnice-gstreamer1
Requires:       pipewire-gstreamer
Requires:       xdg-desktop-portal
%endif

%description
Cutefish desktop web engine based on WPE WebKit 2.54.2 with curl networking,
Skia rendering into DMA-BUF buffers, and GStreamer media.
Built from the cutefishos/cutefish-webkit repository.

%package devel
Summary:        Development files for %{name}
Requires:       %{name}%{?_isa} = %{version}-%{release}

%description devel
Header and pkg-config files for %{name}.

%prep
%setup -c -T
tar -xf %{SOURCE0} --strip-components=1

patch -p1 < %{PATCH1}
patch -p1 < %{PATCH2}
patch -p1 < %{PATCH3}
patch -p1 < %{PATCH4}

%build
# Limit parallel jobs (~1.6 GB RAM per job without LTO/debuginfo) so COPR builders finish within timeout
MEM_MB=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
MAX_JOBS=$(( MEM_MB / 2000 ))
[ "$MAX_JOBS" -lt 1 ] && MAX_JOBS=1
[ "$MAX_JOBS" -gt "%{_smp_build_ncpus}" ] && MAX_JOBS="%{_smp_build_ncpus}"


%cmake -G Ninja \
    -B %{_vpath_builddir} \
    -DPORT=Cutefish \
    -DUSE_LD_LLD=ON \
    -DRuby_EXECUTABLE=%{_bindir}/ruby \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_FLAGS_RELEASE="-O2 -DNDEBUG -g0" \
    -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG -g0" \
    -DCMAKE_EXE_LINKER_FLAGS="%{build_ldflags} -fuse-ld=lld" \
    -DCMAKE_SHARED_LINKER_FLAGS="%{build_ldflags} -fuse-ld=lld" \
    -DENABLE_BUBBLEWRAP_SANDBOX=ON \
    -DBWRAP_EXECUTABLE=%{_bindir}/bwrap \
    -DDBUS_PROXY_EXECUTABLE=%{_bindir}/xdg-dbus-proxy \
    -DENABLE_GPU_PROCESS=OFF \
    -DENABLE_ENCRYPTED_MEDIA=OFF \
    -DENABLE_REMOTE_INSPECTOR=OFF \
    -DENABLE_WEBGL=%{?with_webgl:ON}%{!?with_webgl:OFF} \
    -DENABLE_WEB_RTC=%{?with_webrtc:ON}%{!?with_webrtc:OFF}

# Early failure check: abort before compiling if CMake ignored our flags
grep -q "ENABLE_WEBGL:BOOL=%{?with_webgl:ON}%{!?with_webgl:OFF}" %{_vpath_builddir}/CMakeCache.txt
grep -q "ENABLE_WEB_RTC:BOOL=%{?with_webrtc:ON}%{!?with_webrtc:OFF}" %{_vpath_builddir}/CMakeCache.txt
grep -q "ENABLE_BUBBLEWRAP_SANDBOX:BOOL=ON" %{_vpath_builddir}/CMakeCache.txt


cmake --build %{_vpath_builddir} -j${MAX_JOBS}

%install
%cmake_install

# Separar archivos entre paquete principal y -devel automáticamente
find %{buildroot} \( -type f -o -type l \) -printf '/%%P\n' | sort > all_files.list
grep -E '^(%{_includedir}/|%{_libdir}/pkgconfig/|%{_libdir}/.*\.so$)' all_files.list > devel.list || true
grep -vE '^(%{_includedir}/|%{_libdir}/pkgconfig/|%{_libdir}/.*\.so$)' all_files.list > main.list

%files -f main.list
%license Source/WebCore/LICENSE-APPLE Source/WebCore/LICENSE-LGPL-2.1 Source/JavaScriptCore/COPYING.LIB

%files devel -f devel.list

%changelog
* Sat Dec 12 2026 Packager <packager@example.com> - 2.54.2-0.1.%{snapdate}git
- Initial COPR snapshot from main branch (WebGL and WebRTC OFF)
