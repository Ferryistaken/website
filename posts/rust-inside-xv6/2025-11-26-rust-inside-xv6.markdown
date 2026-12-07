---
layout: post
title: "Rust Inside xv6"
date: 2025-11-26T10:59:13Z
tags: [linux, os, hardware]
description: Writing Rust modules for the x86 xv6 kernel
future: true
words: 911
raw: true
---
<ul><li><a href="#writing-a-rust-module-for-the-xv6-kernel-x86">Writing a Rust module for the xv6 kernel (x86)</a><ul><li><a href="#why">Why?</a></li><li><a href="#setup">Setup</a></li><li><a href="#rust-crate">Rust crate</a><ul><li><a href="#cargo">Cargo</a></li><li><a href="#rust">Rust</a></li></ul></li><li><a href="#c-glue">C Glue</a></li><li><a href="#building-amp-linking">Building &amp; Linking</a><ul><li><a href="#building-rust-target-in-cmake">Building Rust target in CMake</a></li><li><a href="#linking-into-xv6-kernel">Linking into xv6 kernel</a></li></ul></li></ul></li><li><a href="#testing-functionality">Testing Functionality</a></li></ul>
<h2 id="writing-a-rust-module-for-the-xv6-kernel-x86">Writing a Rust module for the xv6 kernel (x86)</h2>
<p>In this short guide I will go over adding Rust “modules” to a base xv6 kernel for the x86 target (although it could be adapted to RISC-V with minimal changes).</p>
<p>While xv6 doesn’t really support “modules” in the same way that the Linux kernel does, here I describe a module simply as a subsystem of the kernel that in this case will be completely done in Rust.</p>
<h3 id="why">Why?</h3>
<p>With this approach you gain memory safety in all the code you abstract to Rust, and only stay unsafe in:</p>
<ol>
<li>The handoff of data from C to Rust and back.
</li>
<li>MMIO and DMA whenever it’s used.
</li>
</ol>
<p>Gaining:</p>
<ol>
<li>No out-of-bounds memory access.
</li>
<li>No dangling pointers.
</li>
<li>No double-free.
</li>
</ol>
<h3 id="setup">Setup</h3>
<p>This approach uses:</p>
<ul>
<li>A standalone Rust crate (<code>rustmod/</code>)</li>
<li>A static library (<code>librustmod.a1</code>)</li>
<li>CMake glue to build Rust before linking the kernel</li>
<li>A minimal C → Rust → C FFI interface</li>
</ul>
<h3 id="rust-crate">Rust crate</h3>
<p>Inside of the root xv6 project, create a <code>rustmod</code> crate:</p>
<pre><code>mkdir rustmod
cd rustmod
cargo init --lib
</code></pre>
<h4 id="cargo">Cargo</h4>
<p>And make this your <code>Cargo.toml</code>:</p>
<pre><code>[package]
name = &quot;rustmod&quot;
version = &quot;0.1.0&quot;
edition = &quot;2021&quot;

[lib]
crate-type = [&quot;staticlib&quot;]

[profile.release]
panic = &quot;abort&quot;
lto = true
codegen-units = 1
</code></pre>
<p>And make this your <code>.cargo/config.toml</code></p>
<pre><code>[build]
target = &quot;i686-unknown-linux-gnu&quot;

[target.i686-unknown-linux-gnu]
linker = &quot;gcc&quot;
rustflags = [
  &quot;-C&quot;, &quot;relocation-model=static&quot;,
  &quot;-C&quot;, &quot;link-arg=-m32&quot;,
  &quot;-C&quot;, &quot;target-feature=-mmx,-sse,-sse2,-sse3,-ssse3,-sse4.1,-sse4.2,-avx,-avx2&quot;,
  &quot;-C&quot;, &quot;soft-float&quot;,
]
</code></pre>
<p>This will make cargo to emit a .a file suitable for linking with the xv6 kernel.</p>
<h4 id="rust">Rust</h4>
<p>Let’s write a basic Rust function to test that everything is working correctly:</p>
<p><code>rustmod/src/lib.rs</code></p>
<pre><code>#![no_std]

use core::panic::PanicInfo;

extern &quot;C&quot; {
    fn c_kputs(msg: *const u8);
}

#[no_mangle]
pub extern &quot;C&quot; fn rust_test() {
    static MSG: &amp;[u8] = b&quot;Rust support loaded\n\0&quot;;

    unsafe {
        c_kputs(MSG.as_ptr());
    }
}

#[panic_handler]
fn panic(_info: &amp;PanicInfo) -&gt; ! {
    loop {}
}
</code></pre>
<ul>
<li><code>#![no_std]</code> is required because the kernel provides no standard library.</li>
<li><code>#[no_mangle]</code> and <code>extern &quot;C&quot;</code> ensure ABI compatibility with xv6.</li>
<li><code>panic = &quot;abort&quot;</code> avoids Rust’s complex unwinding.</li>
</ul>
<h3 id="c-glue">C Glue</h3>
<p>Inside <code>kernel/include/defs.h</code> add:</p>
<pre><code>// external rust
extern void rust_test(void);
</code></pre>
<p>And in <code>console.c</code> add:</p>
<pre><code>void
c_kputs(const char *s)
{
  cprintf(&quot;%s&quot;, s);
}
</code></pre>
<p>Finally, in <code>main()</code> add the <code>rust_test();</code> function:</p>
<pre><code>int
main(void)
{
  ...
  userinit();
  rust_test();
  mpmain();
}
</code></pre>
<h3 id="building-amp-linking">Building &amp; Linking</h3>
<p>The xv6 kernel is built using <code>kernel/CMakeLists.txt</code>. This file has to be modified such that it:</p>
<ul>
<li>Builds the Rust crate via a custom target.</li>
<li>Links the resulting static library into the kernel ELF.</li>
<li>Adds correct dependencies so Rust always builds before the kernel.</li>
</ul>
<h4 id="building-rust-target-in-cmake">Building Rust target in CMake</h4>
<p>Add this to <code>kernel/CMakeLists.txt</code></p>
<pre><code># Path to the rust staticlib
set(RUSTMOD_DIR ${CMAKE_SOURCE_DIR}/rustmod)
set(RUSTMOD_TARGET i686-unknown-linux-gnu)
set(RUSTMOD_LIB ${RUSTMOD_DIR}/target/${RUSTMOD_TARGET}/release/librustmod.a)

# Build the Rust kernel module with cargo
add_custom_target(rustmod_build
    COMMAND cargo build --release
    WORKING_DIRECTORY ${RUSTMOD_DIR}
    BYPRODUCTS ${RUSTMOD_LIB}
    COMMENT &quot;Building Rust kernel module&quot;
)
</code></pre>
<p>Which defines:</p>
<pre><code>cargo build --release --target i686-unknown-linux-gnu
</code></pre>
<p>To output <code>librustmod.a</code>.</p>
<h4 id="linking-into-xv6-kernel">Linking into xv6 kernel</h4>
<p>Find wherever you’re linking the kernel and all kernel objects:</p>
<pre><code>COMMAND ld -m elf_i386 -nostdlib -T kernel.ld ...
        ${kernel_OBJECTS} -b binary initcode entryother
</code></pre>
<p>And change it with:</p>
<pre><code>COMMAND ld -m elf_i386 -nostdlib -T ${CMAKE_CURRENT_SOURCE_DIR}/kernel.ld -o kernel
        ${kernel_OBJECTS} ${RUSTMOD_LIB} -b binary initcode entryother
DEPENDS
        ...
        rustmod_build
</code></pre>
<h2 id="testing-functionality">Testing Functionality</h2>
<p>Finally, when building and starting xv6, you should see:</p>
<pre><code>SeaBIOS (version 1.15.0-1)


iPXE (https://ipxe.org) 00:03.0 CA00 PCI2.10 PnP PMM+1FF8B4A0+1FECB4A0 CA00



Booting from Hard Disk..xv6...
Rust support loaded.             &lt;-- From Rust!
cpu0: starting 0
sb: size 20000 nblocks 19937 ninodes 200 nlog 30 logstart 2 inodestart 32 bmap start 58
init: starting sh
$ ls
.              1 1 512
..             1 1 512
init           2 2 46876
README         2 3 2170
sh             2 4 54604
ls             2 5 48684
cat            2 6 47016
rm             2 7 46448
test_sha256    2 8 48236
test_aes256    2 9 47872
console        3 10 0
$
</code></pre>
