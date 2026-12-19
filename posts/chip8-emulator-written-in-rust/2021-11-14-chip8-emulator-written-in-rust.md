---
layout: post
title: "Building a CHIP-8 Emulator in Rust"
tags: [coding, rust, software, opensource]
date: 2023-08-15T22:53:00Z
usemathjax: true
toc: true
words: 10424
raw: true
---

<div>
      <ul><li><a href="#introduction">Introduction</a></li><li><a href="#project-setup">Project setup</a></li><li><a href="#chip8">CHIP8</a><ul><li><a href="#chip8-description">CHIP8 Description</a><ul><li><a href="#16-8-bit-registers">16 8-bit registers</a></li><li><a href="#4k-bytes-of-memory">4k bytes of memory</a></li><li><a href="#16-bit-index-registers">16-bit index registers</a></li><li><a href="#16-bit-program-counter">16-bit program counter</a></li><li><a href="#16-level-stack">16-level stack</a></li><li><a href="#8-bit-stack-pointer">8-bit stack pointer</a></li><li><a href="#8-bit-delay-timer">8-bit delay timer</a></li><li><a href="#8-bit-sound-timer">8-bit sound timer</a></li><li><a href="#16-input-keys">16 input keys</a></li><li><a href="#64x32-monochrome-display-memory">64x32 monochrome display memory</a></li><li><a href="#implementation-specific-variables">Implementation Specific Variables</a><ul><li><a href="#opcode-function-tables">Opcode Function Tables</a></li></ul></li><li><a href="#class-members">Class Members</a></li></ul></li></ul></li><li><a href="#loading-a-rom">Loading a ROM</a></li><li><a href="#printing-the-video-buffer">Printing the Video Buffer</a></li><li><a href="#loading-the-characters">Loading the Characters</a></li><li><a href="#the-instructions">The Instructions</a></li><li><a href="#function-pointer-table">Function Pointer Table</a><ul><li><a href="#table0-function">Table0 Function</a></li><li><a href="#table8-function">Table8 Function</a></li><li><a href="#tablee-function">TableE Function</a></li><li><a href="#tablef-function">TableF Function</a></li></ul></li><li><a href="#fetch-decode-execute">Fetch, Decode, Execute</a></li><li><a href="#results">Results</a></li><li><a href="#references--acknowledgments">References &amp; Acknowledgments</a></li></ul>
      <p>In this brief writeup, I’ll show you how I wrote my first emulator–an emulator to the CHIP-8 programming language–in Rust.</p>

<h1 id="introduction">Introduction</h1>

<p>This post isn’t supposed to be a step-to-step guide, it may be treated as such, but you will probably find some better guides on the internet. I wrote this emulator a while ago and am just now(~1.5 years later) writing this post, so don’t lynch me for my errors–or better yet; fix them on <a href="https://github.com/Ferryistaken/CHIP8-rs/issues">github</a>.</p>

<p>Skip to the <a href="https://github.com/Ferryistaken/CHIP8-rs">code</a>.</p>

<h1 id="project-setup">Project setup</h1>

<h1 id="chip8">CHIP8</h1>

<h2 id="chip8-description">CHIP8 Description</h2>

<h3 id="16-8-bit-registers">16 8-bit registers</h3>

<p>Registers are small storage locations in the CPU for temporary data storage and operations.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">registers</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">16</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">16</span><span class="p">];</span> <span class="c1">// Registers V0 to VF</span>
</code></pre></div></div>

<h3 id="4k-bytes-of-memory">4k bytes of memory</h3>

<p>Memory is the larger storage used for program instructions, long-term data, and short-term data.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">memory</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">4096</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">4096</span><span class="p">];</span>
</code></pre></div></div>

<h3 id="16-bit-index-registers">16-bit index registers</h3>

<p>The Index Register holds memory addresses for certain operations.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">index_register</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
</code></pre></div></div>

<h3 id="16-bit-program-counter">16-bit program counter</h3>

<p>The Program Counter keeps track of the address for the next instruction to execute.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">program_counter</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="mi">0x200</span><span class="p">;</span> <span class="c1">// The program starts at 0x200</span>
</code></pre></div></div>

<h3 id="16-level-stack">16-level stack</h3>

<p>The stack keeps track of return addresses when calling into functions.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">stack</span><span class="p">:</span> <span class="p">[</span><span class="nb">u16</span><span class="p">;</span> <span class="mi">16</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">16</span><span class="p">];</span>
</code></pre></div></div>

<h3 id="8-bit-stack-pointer">8-bit stack pointer</h3>

<p>The Stack Pointer points to the top-most level of the stack.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">stack_pointer</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
</code></pre></div></div>

<h3 id="8-bit-delay-timer">8-bit delay timer</h3>

<p>The delay timer in CHIP-8 decrements at a rate of 60Hz until it reaches zero.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">// 8-bit delay timer</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">delay_timer</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
</code></pre></div></div>

<h3 id="8-bit-sound-timer">8-bit sound timer</h3>

<p>When the sound timer is set to a value greater than zero, a beep is produced and it decrements at a rate of 60Hz until it reaches zero.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">// 8-bit sound timer</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">sound_timer</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
</code></pre></div></div>

<h3 id="16-input-keys">16 input keys</h3>

<p>CHIP-8 has 16 input keys, typically represented by the hexadecimal numbers 0 through F.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">// Keys 0x0 through 0xF.</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">keypad</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">16</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">16</span><span class="p">];</span>
</code></pre></div></div>

<h3 id="64x32-monochrome-display-memory">64x32 monochrome display memory</h3>
<p>CHIP-8 has a monochrome display of 64x32 pixels.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">// Display, 64x32.</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">video</span><span class="p">:</span> <span class="p">[</span><span class="nb">u32</span><span class="p">;</span> <span class="mi">64</span> <span class="o">*</span> <span class="mi">32</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">64</span> <span class="o">*</span> <span class="mi">32</span><span class="p">];</span>
</code></pre></div></div>

<h3 id="implementation-specific-variables">Implementation Specific Variables</h3>

<h4 id="opcode-function-tables">Opcode Function Tables</h4>

<p>For a CHIP-8 emulator, using function tables is a common and efficient way to handle opcodes. By mapping each opcode to a specific function that implements it, you can avoid a large switch or match statement.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">// Main opcode table</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">table</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xF</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="nn">Chip8</span><span class="p">::</span><span class="n">OP_ERR</span><span class="p">;</span> <span class="mi">0xF</span><span class="o">+</span><span class="mi">1</span><span class="p">];</span>

<span class="c1">// Sub-tables for opcodes that begin with 0, 8, E, and F</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">table0</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="nn">Chip8</span><span class="p">::</span><span class="n">OP_ERR</span><span class="p">;</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">];</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">table8</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="nn">Chip8</span><span class="p">::</span><span class="n">OP_ERR</span><span class="p">;</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">];</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">tableE</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="nn">Chip8</span><span class="p">::</span><span class="n">OP_ERR</span><span class="p">;</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">];</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">tableF</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0x65</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="nn">Chip8</span><span class="p">::</span><span class="n">OP_ERR</span><span class="p">;</span> <span class="mi">0x65</span><span class="o">+</span><span class="mi">1</span><span class="p">];</span>
</code></pre></div></div>
<p><br /></p>

<ul>
  <li><code class="language-plaintext highlighter-rouge">table</code>: This is the primary opcode table. Each index of this array corresponds to the first half-byte (nibble) of an opcode. For example, any opcode that starts with ‘8’ (like 8xy0, 8xy1, etc.) would be found at table[8].</li>
  <li><code class="language-plaintext highlighter-rouge">table0</code>: This is a sub-table for opcodes that begin with ‘0’. It helps differentiate between instructions like 00E0 and 00EE.</li>
  <li><code class="language-plaintext highlighter-rouge">table8</code>: A sub-table for opcodes that start with ‘8’. As the CHIP-8 has multiple instructions starting with ‘8’, this table distinguishes between them based on the last nibble.</li>
  <li><code class="language-plaintext highlighter-rouge">tableE</code>: Similarly, this table is for opcodes that begin with ‘E’, allowing for differentiation between instructions like ExA1 and Ex9E.</li>
  <li><code class="language-plaintext highlighter-rouge">tableF</code>: This table handles a range of opcodes that start with ‘F’, with their differentiation based on the second byte of the opcode.</li>
</ul>

<p>The <code class="language-plaintext highlighter-rouge">add_table</code> (shown below) function initializes these tables by associating each opcode with its respective function (or method). For instance, the opcode 8xy1 (OR operation between Vx and Vy) would be assigned to the Chip8::OP_8xy1 function.</p>

<h3 id="class-members">Class Members</h3>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">pub</span> <span class="k">struct</span> <span class="n">Chip8</span> <span class="p">{</span>
    <span class="n">registers</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">16</span><span class="p">],</span>
    <span class="n">memory</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">4096</span><span class="p">],</span>
    <span class="n">index_register</span><span class="p">:</span> <span class="nb">u16</span><span class="p">,</span>
    <span class="n">program_counter</span><span class="p">:</span> <span class="nb">u16</span><span class="p">,</span>
    <span class="n">stack</span><span class="p">:</span> <span class="p">[</span><span class="nb">u16</span><span class="p">;</span> <span class="mi">16</span><span class="p">],</span>
    <span class="n">stack_pointer</span><span class="p">:</span> <span class="nb">u8</span><span class="p">,</span>
    <span class="n">delay_timer</span><span class="p">:</span> <span class="nb">u8</span><span class="p">,</span>
    <span class="n">sound_timer</span><span class="p">:</span> <span class="nb">u8</span><span class="p">,</span>
    <span class="n">keypad</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">16</span><span class="p">],</span>
    <span class="k">pub</span> <span class="n">video</span><span class="p">:</span> <span class="p">[</span><span class="nb">u32</span><span class="p">;</span> <span class="mi">64</span> <span class="o">*</span> <span class="mi">32</span><span class="p">],</span>
    <span class="n">op_code</span><span class="p">:</span> <span class="nb">u16</span><span class="p">,</span>
    <span class="n">table</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xF</span><span class="o">+</span><span class="mi">1</span><span class="p">],</span>
    <span class="n">table0</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">],</span>
    <span class="n">table8</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">],</span>
    <span class="n">tableE</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0xE</span><span class="o">+</span><span class="mi">1</span><span class="p">],</span>
    <span class="n">tableF</span><span class="p">:</span> <span class="p">[</span><span class="k">fn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="n">Chip8</span><span class="p">);</span> <span class="mi">0x65</span><span class="o">+</span><span class="mi">1</span><span class="p">],</span>
    <span class="n">debug_mode</span><span class="p">:</span> <span class="nb">bool</span><span class="p">,</span>
<span class="p">}</span>
</code></pre></div></div>

<h1 id="loading-a-rom">Loading a ROM</h1>

<p>In a CHIP-8 emulator, the most crucial task after initializing the system is loading a ROM (Read Only Memory) that contains the game or program we want to run. Let’s delve into how the load_rom function works.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="cd">/// Loads a given rom into memory, starting from memory address 0x200</span>
<span class="k">pub</span> <span class="k">fn</span> <span class="nf">load_rom</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">,</span> <span class="n">path</span><span class="p">:</span> <span class="n">PathBuf</span><span class="p">)</span> <span class="p">{</span>
</code></pre></div></div>

<p><strong>Purpose</strong>:
This function is designed to load a provided ROM file into the emulator’s memory. It expects a PathBuf which is the path to the ROM file you want to load.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="n">start_address</span> <span class="o">=</span> <span class="mi">0x200</span><span class="p">;</span>
</code></pre></div></div>

<p><strong>Start Address</strong>:
In the CHIP-8 system, the memory address 0x200 is the conventional starting point for most ROMs. The memory before this address is typically reserved for the system’s use, like the CHIP-8 interpreter itself and the font set.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">buf</span><span class="p">:</span> <span class="nb">Vec</span><span class="o">&lt;</span><span class="nb">u8</span><span class="o">&gt;</span> <span class="o">=</span> <span class="nn">Vec</span><span class="p">::</span><span class="nf">new</span><span class="p">();</span>
</code></pre></div></div>

<p><strong>Byte Buffer</strong>:
The buf vector will temporarily store the bytes read from the ROM file. It’s initialized as an empty vector of bytes (u8).</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">for</span> <span class="n">byte</span> <span class="k">in</span> <span class="n">file</span><span class="nf">.bytes</span><span class="p">()</span> <span class="p">{</span>
    <span class="k">let</span> <span class="n">byte</span> <span class="o">=</span> <span class="k">match</span> <span class="n">byte</span> <span class="p">{</span>
        <span class="nf">Ok</span><span class="p">(</span><span class="n">byte</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">byte</span><span class="p">,</span>
        <span class="nf">Err</span><span class="p">(</span><span class="n">error</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="nd">panic!</span><span class="p">(</span><span class="s">"Provided rom is not a valid binary. {:?}"</span><span class="p">,</span> <span class="n">error</span><span class="p">),</span>
    <span class="p">};</span>
    <span class="n">buf</span><span class="nf">.push</span><span class="p">(</span><span class="n">byte</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Reading the ROM</strong>:
I then iterate over each byte in the ROM file. If a byte is successfully read, it’s added to the buf vector. However, if there’s any error while reading, the program will panic and provide an error message indicating that the ROM might not be a valid binary.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">for</span> <span class="n">i</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="n">buf</span><span class="nf">.len</span><span class="p">()</span> <span class="p">{</span>
    <span class="k">self</span><span class="py">.memory</span><span class="p">[</span><span class="n">start_address</span> <span class="o">+</span> <span class="n">i</span><span class="p">]</span> <span class="o">=</span> <span class="n">buf</span><span class="p">[</span><span class="n">i</span><span class="p">];</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Loading into CHIP-8 Memory</strong>:
Once the ROM’s bytes are stored in the buffer, I proceed to load each byte into the CHIP-8’s memory, starting from the start_address (0x200). This loop efficiently transfers the program from our buffer to the emulator’s memory.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">if</span> <span class="p">(</span><span class="k">self</span><span class="py">.debug_mode</span><span class="p">)</span> <span class="p">{</span>
    <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"ROM Loaded"</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Completion Message</strong>:
Finally, if the debug_mode is enabled, a message indicating the successful loading of the ROM will be printed.</p>

<p>In conclusion, the load_rom function is essential for the emulator’s operation, ensuring that the game or program ROM is correctly loaded into memory and ready for execution.</p>

<h1 id="printing-the-video-buffer">Printing the Video Buffer</h1>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">pub</span> <span class="k">fn</span> <span class="nf">pretty_print_video</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
</code></pre></div></div>

<p><strong>Purpose</strong>:
This function’s primary role is to render the video buffer of the CHIP-8 emulator in a more visually-pleasing manner on the console.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nd">print!</span><span class="p">(</span><span class="s">"</span><span class="se">\x1B</span><span class="s">[2J</span><span class="se">\x1B</span><span class="s">[1;1H"</span><span class="p">);</span>
</code></pre></div></div>

<p><strong>Console Clear and Reset</strong>:
This line employs ANSI escape codes to clear the console and move the cursor to the top-left position. This is done so that each frame from the video buffer is drawn on a fresh screen, preventing overlap and ensuring clarity.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="k">mut</span> <span class="n">new_vec</span> <span class="o">=</span> <span class="k">self</span><span class="py">.video</span><span class="nf">.iter</span><span class="p">()</span><span class="nf">.peekable</span><span class="p">();</span>
<span class="k">let</span> <span class="k">mut</span> <span class="n">rows</span><span class="p">:</span> <span class="nb">Vec</span><span class="o">&lt;</span><span class="nb">Vec</span><span class="o">&lt;</span><span class="n">_</span><span class="o">&gt;&gt;</span> <span class="o">=</span> <span class="nd">vec!</span><span class="p">[];</span>
</code></pre></div></div>

<p><strong>Initialization</strong>:
We first convert the video buffer into an iterator that also supports the peek method. We also create an empty rows vector that will later store the video data in row-wise chunks.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">while</span> <span class="n">new_vec</span><span class="nf">.peek</span><span class="p">()</span><span class="nf">.is_some</span><span class="p">()</span> <span class="p">{</span>
    <span class="k">let</span> <span class="n">chunk</span><span class="p">:</span> <span class="nb">Vec</span><span class="o">&lt;</span><span class="n">_</span><span class="o">&gt;</span> <span class="o">=</span> <span class="n">new_vec</span><span class="nf">.by_ref</span><span class="p">()</span><span class="nf">.take</span><span class="p">(</span><span class="mi">64</span><span class="p">)</span><span class="nf">.collect</span><span class="p">();</span>
    <span class="n">rows</span><span class="nf">.push</span><span class="p">(</span><span class="n">chunk</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Chunking Video Buffer</strong>:
CHIP-8 has a resolution of 64x32 pixels. Here, we take the linear video buffer and split it into rows of 64 pixels each. These rows are stored in the rows vector, making it easier to print them line by line.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">for</span> <span class="n">row</span> <span class="k">in</span> <span class="n">rows</span> <span class="p">{</span>
    <span class="k">let</span> <span class="k">mut</span> <span class="n">current_row</span> <span class="o">=</span> <span class="s">""</span><span class="nf">.to_string</span><span class="p">();</span>
</code></pre></div></div>

<p><strong>Iterating Over Rows</strong>:
For each row in our rows vector, we initiate an empty string current_row that will represent the current line of pixels.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">for</span> <span class="n">pixel</span> <span class="k">in</span> <span class="n">row</span> <span class="p">{</span>
    <span class="k">if</span> <span class="p">(</span><span class="n">pixel</span> <span class="o">==</span> <span class="o">&amp;</span><span class="p">(</span><span class="mi">0xFFFFFFFF</span> <span class="k">as</span> <span class="nb">u32</span><span class="p">))</span> <span class="p">{</span>
        <span class="n">current_row</span><span class="nf">.push</span><span class="p">(</span><span class="sc">'█'</span><span class="p">);</span>
    <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
        <span class="n">current_row</span><span class="nf">.push</span><span class="p">(</span><span class="sc">' '</span><span class="p">);</span>
    <span class="p">}</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Pixel Representation</strong>:
For each pixel in the row, we check its value. If the pixel’s value is 0xFFFFFFFF (which typically represents a white or “on” pixel in CHIP-8), we append a ‘█’ character to the current_row string. This character provides a filled visual representation. If the pixel is not ‘on’, we append a space to represent the “off” state.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nd">println!</span><span class="p">(</span><span class="s">"{}"</span><span class="p">,</span> <span class="n">current_row</span><span class="p">);</span>
</code></pre></div></div>

<p><strong>Printing the Row</strong>:
Lastly, we print out the constructed current_row string. This process is repeated for all rows, thus rendering the entire frame from the video buffer.</p>

<h1 id="loading-the-characters">Loading the Characters</h1>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">fn</span> <span class="nf">load_fonts</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
</code></pre></div></div>

<p><strong>Purpose</strong>:
This function is designed to load the CHIP-8’s built-in fontset into the emulator’s memory. This fontset contains graphical representations for the hexadecimal numbers 0 through F.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="n">fontset</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">80</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 0</span>
            <span class="mi">0x20</span><span class="p">,</span> <span class="mi">0x60</span><span class="p">,</span> <span class="mi">0x20</span><span class="p">,</span> <span class="mi">0x20</span><span class="p">,</span> <span class="mi">0x70</span><span class="p">,</span> <span class="c1">// 1</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 2</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 3</span>
            <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="c1">// 4</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 5</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 6</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0x20</span><span class="p">,</span> <span class="mi">0x40</span><span class="p">,</span> <span class="mi">0x40</span><span class="p">,</span> <span class="c1">// 7</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 8</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x10</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// 9</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="c1">// A</span>
            <span class="mi">0xE0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xE0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xE0</span><span class="p">,</span> <span class="c1">// B</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// C</span>
            <span class="mi">0xE0</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0x90</span><span class="p">,</span> <span class="mi">0xE0</span><span class="p">,</span> <span class="c1">// D</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="c1">// E</span>
            <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0xF0</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="mi">0x80</span><span class="p">,</span> <span class="c1">// F];</span>
        <span class="p">];</span>
</code></pre></div></div>

<p><strong>Fontset Declaration</strong>:
The fontset array contains the binary representations of the 16 characters (0-F) used in CHIP-8. Each character is 5 bytes long and can be rendered on a 4x5 pixel grid.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">let</span> <span class="n">fontset_start_address</span> <span class="o">=</span> <span class="mi">0x50</span><span class="p">;</span>
</code></pre></div></div>

<p><strong>Fontset Memory Location</strong>:
The fontset is loaded into a predefined starting address in memory, which is 0x50 or 80 in decimal. This is the standard location for the fontset in a typical CHIP-8 implementation.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">if</span> <span class="p">(</span><span class="k">self</span><span class="py">.debug_mode</span><span class="p">)</span> <span class="p">{</span>
    <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Loading fontset"</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Debug Mode Check</strong>:
If the emulator is running in debug mode, it will print a message to the console indicating that the fontset loading process has begun.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">for</span> <span class="n">i</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="n">fontset</span><span class="nf">.len</span><span class="p">()</span> <span class="p">{</span>
    <span class="k">self</span><span class="py">.memory</span><span class="p">[</span><span class="n">fontset_start_address</span> <span class="o">+</span> <span class="n">i</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="n">fontset</span><span class="p">[</span><span class="n">i</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
<span class="p">}</span>
</code></pre></div></div>

<p><strong>Loading the Fontset into Memory</strong>:
This loop iterates through every byte in the fontset array and places each byte into the corresponding location in the emulator’s memory. It starts at fontset_start_address and continues until the entire fontset is loaded.</p>

<h1 id="the-instructions">The Instructions</h1>

<p><strong>OP_00E0 - Clear Screen</strong>
This opcode clears the screen by setting all pixels in the video buffer to zero.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">pub</span> <span class="k">fn</span> <span class="nf">OP_00E0</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="c1">// set video buffer to zero</span>
        <span class="k">self</span><span class="py">.video</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="mi">2048</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_00EE - Return from subroutine</strong>
This opcode handles the end of a subroutine call. It decrements the stack pointer and sets the program counter back to the address at the top of the stack, effectively returning to where the subroutine was called.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_00EE</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">self</span><span class="py">.stack_pointer</span> <span class="o">=</span> <span class="k">self</span><span class="py">.stack_pointer</span> <span class="o">-</span> <span class="mi">1</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.program_counter</span> <span class="o">=</span> <span class="k">self</span><span class="py">.stack</span><span class="p">[</span><span class="k">self</span><span class="py">.stack_pointer</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_1nnn - Jump to location NNN</strong>
This opcode sets the program counter directly to the address NNN, effectively making the program jump to this new address.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_1nnn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="c1">// using 0x0FFF I can take the NNN from the opcode while leaving the one</span>
        <span class="k">let</span> <span class="n">address</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0FFF</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.program_counter</span> <span class="o">=</span> <span class="n">address</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_2nnn - Call subroutine at location NNN</strong>
This opcode calls a subroutine. The current program counter is saved to the stack, then the stack pointer is incremented, and the program counter is set to the address NNN.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_2nnn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">address</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0FFF</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.stack</span><span class="p">[</span><span class="k">self</span><span class="py">.stack_pointer</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.program_counter</span><span class="p">;</span>
        <span class="k">self</span><span class="py">.stack_pointer</span> <span class="o">=</span> <span class="k">self</span><span class="py">.stack_pointer</span> <span class="o">+</span> <span class="mi">1</span><span class="p">;</span>
        <span class="k">self</span><span class="py">.program_counter</span> <span class="o">=</span> <span class="n">address</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_3xkk - Skip next instruction if Vx = kk</strong>
This opcode checks if register Vx contains the value kk. If true, it skips the next instruction by incrementing the program counter by 2.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_3xkk</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">;</span>

        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">match</span> <span class="nn">u8</span><span class="p">::</span><span class="nf">try_from</span><span class="p">(</span><span class="n">byte</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(</span><span class="n">number</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">number</span><span class="p">,</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">error</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="nd">panic!</span><span class="p">(</span>
                <span class="s">"Could not turn u16 into u8 in OPCODE: 3XKK. Error: {}"</span><span class="p">,</span>
                <span class="n">error</span>
            <span class="p">),</span>
        <span class="p">};</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">==</span> <span class="n">byte</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_4xkk - Skip next instruction if Vx != kk</strong>
Similar to the opcode above, but this opcode checks if register Vx does not contain the value kk. If true, it skips the next instruction.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_4xkk</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">;</span>

        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">match</span> <span class="nn">u8</span><span class="p">::</span><span class="nf">try_from</span><span class="p">(</span><span class="n">byte</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(</span><span class="n">number</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">number</span><span class="p">,</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">error</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="nd">panic!</span><span class="p">(</span>
                <span class="s">"Could not turn u16 into u8 in OPCODE: 3XKK. Error: {}"</span><span class="p">,</span>
                <span class="n">error</span>
            <span class="p">),</span>
        <span class="p">};</span>

        <span class="c1">// this != is the only difference from the function above</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">!=</span> <span class="n">byte</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_5xy0 - Skip next instruction if Vx = Vy</strong>
This opcode compares the values of two registers, Vx and Vy. If their values are equal, the next instruction is skipped.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_5xy0</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">==</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_6xkk - Set Vx = kk</strong>
This opcode directly sets the value of register Vx to kk.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_6xkk</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">;</span>

        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">match</span> <span class="nn">u8</span><span class="p">::</span><span class="nf">try_from</span><span class="p">(</span><span class="n">byte</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(</span><span class="n">number</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">number</span><span class="p">,</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">error</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="nd">panic!</span><span class="p">(</span>
                <span class="s">"Could not turn u16 into u8 in OPCODE 6XKK. Error: {}"</span><span class="p">,</span>
                <span class="n">error</span>
            <span class="p">),</span>
        <span class="p">};</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="n">byte</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>

    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_7xkk - Set Vx = Vx + kk</strong>
This opcode adds the value kk to register Vx and then stores the result back into Vx. If there’s an overflow, it wraps around.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_7xkk</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="k">as</span> <span class="nb">u8</span><span class="p">)</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="p">(((</span><span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span> <span class="o">+</span> <span class="n">byte</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span> <span class="o">%</span> <span class="mi">256</span><span class="p">)</span> <span class="k">as</span> <span class="nb">u8</span><span class="p">;</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy0 - Set Vx = Vy</strong>
This opcode copies the value from register Vy to register Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy0</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy1 - Set Vx = Vx OR Vy</strong>
This opcode performs a bitwise OR operation between the values in registers Vx and Vy, then stores the result back into Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy1</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="p">|</span><span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy2</strong> - Set Vx = Vx AND Vy</p>

<p>Functionality: Bitwise AND of Vx and Vy.</p>

<p>Implementation Details: The values of registers Vx and Vy are obtained from the opcode. The value at register Vx is then bitwise AND-ed with the value at register Vy, and the result is stored back in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy2</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">&amp;=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy3</strong> - Set Vx = Vx XOR Vy</p>

<p>Functionality: Bitwise XOR of Vx and Vy.</p>

<p>Implementation Details: The values of registers Vx and Vy are obtained from the opcode. The value at register Vx is then bitwise XOR-ed with the value at register Vy, and the result is stored back in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy3</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">^=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy4</strong> - Set Vx = Vx + Vy, set VF = carry.</p>

<p>Functionality: Adds Vx and Vy. Checks for an overflow.</p>

<p>Implementation Details: If the result exceeds 255, the VF register is set to 1 (indicating a carry). Otherwise, it’s set to 0. Only the lowest 8 bits of the result are kept and stored back in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy4</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">let</span> <span class="n">sum</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span> <span class="o">+</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">;</span>

        <span class="k">if</span> <span class="n">sum</span> <span class="o">&gt;</span> <span class="mi">255</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">1</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
        <span class="p">}</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="p">(</span><span class="n">sum</span> <span class="o">&amp;</span> <span class="mi">0xFF</span><span class="p">)</span> <span class="k">as</span> <span class="nb">u8</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy5</strong> - Set Vx = Vx - Vy, set VF = NOT borrow.</p>

<p>Functionality: Subtracts Vy from Vx. Checks if there’s a borrow.</p>

<p>Implementation Details: If Vx &gt; Vy, VF is set to 1 (no borrow). If Vy &gt; Vx, VF is set to 0 (indicates a borrow). The result of the subtraction is then stored back in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy5</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">&gt;</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">1</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
        <span class="p">}</span>


        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span><span class="nf">.wrapping_sub</span><span class="p">(</span><span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy6</strong> - Set Vx = Vx SHR 1.</p>

<p>Functionality: Bitwise shift right of Vx.</p>

<p>Implementation Details: If the least-significant bit of Vx is 1, then VF is set to 1; otherwise, it’s 0. The value in Vx is then halved (shifted right by one bit).</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy6</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="c1">// Save LSB in VF</span>
        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">&amp;</span> <span class="mi">0x1</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span><span class="nf">.shr_assign</span><span class="p">(</span><span class="mi">1</span><span class="p">);</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xy7</strong> - SUBN Vx, Vy</p>

<p>Functionality: Subtract Vx from Vy.</p>

<p>Implementation Details: If Vy &gt; Vx, VF is set to 1 (no borrow). If Vx &gt; Vy, VF is set to 0 (indicates a borrow). The result of Vy - Vx is then stored back in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xy7</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">&gt;</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">1</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
        <span class="p">}</span>

        <span class="c1">//self.registers[Vx as usize] = self.registers[Vy as usize] - self.registers[Vx as usize];</span>
        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span><span class="nf">.wrapping_sub</span><span class="p">(</span><span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_8xyE</strong> - Set Vx = Vx SHL 1.</p>

<p>Functionality: Bitwise shift left of Vx.</p>

<p>Implementation Details: If the most-significant bit of Vx is 1, then VF is set to 1; otherwise, it’s 0. The value in Vx is then doubled (shifted left by one bit).</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_8xyE</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="c1">// save MSB in VF</span>
        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">&amp;</span> <span class="mi">0x80</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">7</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span><span class="nf">.shl_assign</span><span class="p">(</span><span class="mi">1</span><span class="p">);</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_9xy0</strong> - Skip next instruction if Vx != Vy</p>

<p>Functionality: Conditional instruction skipping.</p>

<p>Implementation Details: If the values in registers Vx and Vy are not equal, the program counter is increased by 2, effectively skipping the next instruction.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_9xy0</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">!=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Annn</strong> - set I = nnn</p>

<p>Functionality: Sets the index register to the value nnn from the opcode.</p>

<p>Implementation Details: The value nnn from the opcode is directly assigned to the index register.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Annn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">address</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0FFF</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.index_register</span> <span class="o">=</span> <span class="n">address</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Bnnn</strong> - Jump to location nnn + V0</p>

<p>Functionality: Sets the program counter to the address nnn + the value in register V0.</p>

<p>Implementation Details: The program counter is adjusted to the new address computed as the sum of nnn and the value in register V0.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Bnnn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">address</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0FFF</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.program_counter</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span> <span class="o">+</span> <span class="n">address</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Cxkk</strong> - Set Vx = random byte AND kk.</p>

<p>Functionality: Sets Vx to the result of a bitwise AND operation between a random byte and kk.</p>

<p>Implementation Details: A random byte is generated and bitwise AND-ed with the value kk. The result is then stored in register Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Cxkk</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">;</span>

        <span class="k">let</span> <span class="n">byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">match</span> <span class="nn">u8</span><span class="p">::</span><span class="nf">try_from</span><span class="p">(</span><span class="n">byte</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(</span><span class="n">number</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">number</span><span class="p">,</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">error</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="nd">panic!</span><span class="p">(</span>
                <span class="s">"Could not turn u16 into u8 in OPCODE CXKK. Error: {}"</span><span class="p">,</span>
                <span class="n">error</span>
            <span class="p">),</span>
        <span class="p">};</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="nf">.rand_byte</span><span class="p">()</span> <span class="o">&amp;</span> <span class="n">byte</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Dxyn</strong> - Display n-byte sprite starting at memory location I at (Vx, Vy), set VF = collision.</p>

<p>Functionality: Draws a sprite on the display.</p>

<p>Implementation Details: The sprite data starts at the memory location pointed to by the index register. The sprite is drawn at coordinates (Vx, Vy) and has a height of n bytes. If a sprite pixel collides with an existing pixel on the screen, VF is set to 1.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Dxyn</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">Vy</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00F0</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">4</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">height</span> <span class="o">=</span> <span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x000F</span><span class="p">;</span>
        <span class="k">let</span> <span class="n">VIDEO_WIDTH</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="mi">64</span><span class="p">;</span>
        <span class="k">let</span> <span class="n">VIDEO_HEIGHT</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="mi">32</span><span class="p">;</span>

        <span class="c1">// wrap if going over boundaries</span>
        <span class="k">let</span> <span class="n">x_pos</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">%</span> <span class="n">VIDEO_WIDTH</span><span class="p">;</span>
        <span class="k">let</span> <span class="n">y_pos</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vy</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">%</span> <span class="n">VIDEO_HEIGHT</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

        <span class="k">for</span> <span class="n">row</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="n">height</span> <span class="p">{</span>
            <span class="k">let</span> <span class="n">sprite_byte</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.index_register</span> <span class="o">+</span> <span class="n">row</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>

            <span class="k">for</span> <span class="n">col</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="mi">8</span> <span class="p">{</span>
                <span class="k">let</span> <span class="n">sprite_pixel</span> <span class="o">=</span> <span class="n">sprite_byte</span> <span class="o">&amp;</span> <span class="p">((</span><span class="mi">0x80</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="n">col</span> <span class="k">as</span> <span class="nb">u32</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">)</span> <span class="k">as</span> <span class="nb">u8</span><span class="p">);</span>
                <span class="c1">// casting without error checking here is fine because col and raw wil alwyays be lower than 255(they are 64 and 32)</span>
                <span class="c1">//let mut screen_pixel = self.video[(((y_pos as u16 + row) * (VIDEO_WIDTH as u16) + (x_pos as u16) + col)) as usize];</span>

                <span class="c1">// TODO: Fix this, sometimes the index is out of bounds because rust doesn't wrap,</span>
                <span class="c1">// so all subtractions and all additions should be wrapping_sub() and wrapping_add()</span>
                <span class="c1">// instead of normal + and -.</span>
                <span class="k">let</span> <span class="n">video_index</span> <span class="o">=</span> <span class="p">((</span><span class="n">y_pos</span> <span class="k">as</span> <span class="nb">u16</span> <span class="o">+</span> <span class="n">row</span><span class="p">)</span> <span class="o">*</span> <span class="p">(</span><span class="n">VIDEO_WIDTH</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span> <span class="o">+</span> <span class="p">(</span><span class="n">x_pos</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span> <span class="o">+</span> <span class="n">col</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">;</span>

                <span class="c1">// sprite pixel is on</span>
                <span class="k">if</span> <span class="n">sprite_pixel</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
                    <span class="c1">// screen pixel also on - collision</span>
                    <span class="k">if</span> <span class="k">self</span><span class="py">.video</span><span class="p">[</span><span class="n">video_index</span><span class="p">]</span> <span class="o">==</span> <span class="mi">0xFFFFFFFF</span> <span class="p">{</span>
                        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="mi">0xF</span><span class="p">]</span> <span class="o">=</span> <span class="mi">1</span><span class="p">;</span>
                    <span class="p">}</span>

                    <span class="c1">// Effectively XOR with the sprite pixel</span>
                    <span class="k">self</span><span class="py">.video</span><span class="p">[</span><span class="n">video_index</span><span class="p">]</span> <span class="o">^=</span> <span class="mi">0xFFFFFFFF</span><span class="p">;</span>
                <span class="p">}</span>
            <span class="p">}</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Ex9E</strong> - Skip next instruction if key with the value of Vx is pressed.</p>

<p>Functionality: Conditional instruction skipping based on key press.</p>

<p>Implementation Details: If the key corresponding to the value in register Vx is currently pressed, the program counter is increased by 2, effectively skipping the next instruction.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Ex9E</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">key</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="n">key</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_ExA1</strong> - Skip next instruction if key with the value of Vx is not pressed.</p>

<p>Functionality: Conditional instruction skipping based on key release.</p>

<p>Implementation Details: If the key corresponding to the value in register Vx is currently not pressed, the program counter is increased by 2, effectively skipping the next instruction.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_ExA1</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">key</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="n">key</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">==</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx07</strong> - Set Vx = delay timer value</p>

<p>Functionality: Sets register Vx to the value of the delay timer.</p>

<p>Implementation Details: Vx is extracted from the opcode, and its value is set to the current value of the delay timer.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx07</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.delay_timer</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx0A</strong> - Wait for a key press, store the value of the key in Vx</p>

<p>Functionality: Halts execution until a key press is detected, then stores the key value in Vx.</p>

<p>Implementation Details: The function checks each key in the keypad array. If a key is pressed (has a non-zero value), the corresponding key value is stored in Vx. If no keys are pressed, the program counter is decremented by 2, effectively halting the program and rerunning the same opcode until a key is pressed.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx0A</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">0</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">1</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">1</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">2</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">3</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">3</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">4</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">4</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">5</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">5</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">6</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">6</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">7</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">7</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">8</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">8</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">9</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">9</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">10</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">10</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">11</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">11</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">12</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">12</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">13</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">13</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">14</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">14</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="k">if</span> <span class="k">self</span><span class="py">.keypad</span><span class="p">[</span><span class="mi">15</span><span class="p">]</span> <span class="o">!=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="mi">15</span><span class="p">;</span>
        <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.program_counter</span> <span class="o">-=</span> <span class="mi">2</span><span class="p">;</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx15</strong> - Set delay timer = Vx</p>

<p>Functionality: Sets the delay timer to the value in Vx.</p>

<p>Implementation Details: Vx is extracted from the opcode, and the delay timer’s value is set to the value in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx15</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.delay_timer</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx18</strong> - Set sound timer = Vx</p>

<p>Functionality: Sets the sound timer to the value in Vx.</p>

<p>Implementation Details: Vx is extracted from the opcode, and the sound timer’s value is set to the value in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx18</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.sound_timer</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx1E</strong> - Set I = I + Vx</p>

<p>Functionality: Increments the index register I by the value in Vx.</p>

<p>Implementation Details: Vx is extracted from the opcode, and the index register’s value is increased by the value in Vx.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx1E</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">self</span><span class="py">.index_register</span> <span class="o">+=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx29</strong> - Set I = location of sprite for digit Vx</p>

<p>Functionality: Sets I to the starting address of the sprite data for a given digit in Vx.</p>

<p>Implementation Details: The function calculates the starting address of the sprite (5 bytes per sprite) and assigns it to the index register.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx29</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="n">digit</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="k">let</span> <span class="n">fontset_start_address</span> <span class="o">=</span> <span class="mi">0x50</span><span class="p">;</span>

        <span class="k">self</span><span class="py">.index_register</span> <span class="o">=</span> <span class="p">(</span><span class="n">fontset_start_address</span> <span class="o">+</span> <span class="p">(</span><span class="mi">5</span><span class="o">*</span><span class="n">digit</span><span class="p">))</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx33</strong> - Store BCD representation of Vx in memory locations I, I+1, and I+2</p>

<p>Functionality: Converts Vx into its BCD (Binary-Coded Decimal) representation and stores the digits in memory.</p>

<p>Implementation Details: Vx is extracted and broken down into its ones, tens, and hundreds digits. These are then stored in consecutive memory locations starting at I.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx33</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>
        <span class="k">let</span> <span class="k">mut</span> <span class="n">value</span><span class="p">:</span> <span class="nb">u8</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">Vx</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>

        <span class="c1">// ones place</span>
        <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.index_register</span> <span class="o">+</span> <span class="mi">2</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="n">value</span> <span class="o">%</span> <span class="mi">10</span><span class="p">;</span>
        <span class="n">value</span> <span class="o">/=</span> <span class="mi">10</span><span class="p">;</span>

        <span class="c1">// tens place</span>
        <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.index_register</span> <span class="o">+</span> <span class="mi">1</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="n">value</span> <span class="o">%</span> <span class="mi">10</span><span class="p">;</span>
        <span class="n">value</span> <span class="o">/=</span> <span class="mi">10</span><span class="p">;</span>

        <span class="c1">// hundreds place</span>
        <span class="k">self</span><span class="py">.memory</span><span class="p">[</span><span class="k">self</span><span class="py">.index_register</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="n">value</span> <span class="o">%</span> <span class="mi">10</span><span class="p">;</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx55</strong> - Store registers V0 to VX in memory starting at location I</p>

<p>Functionality: Stores the values of registers V0 through Vx in memory starting at the address in I.</p>

<p>Implementation Details: For each register from V0 to Vx, the function stores its value in memory, beginning at the address specified by the index register.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx55</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">for</span> <span class="n">i</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="p">(</span><span class="n">Vx</span> <span class="o">+</span><span class="mi">1</span><span class="p">)</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.index_register</span> <span class="o">+</span> <span class="n">i</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">i</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_Fx65</strong> - Read registers V0 through Vx from memory starting at location I</p>

<p>Functionality: Populates registers V0 through Vx with values from memory starting at the address in I.</p>

<p>Implementation Details: For each register from V0 to Vx, the function assigns it the value found in memory, starting at the address in the index register.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_Fx65</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">Vx</span><span class="p">:</span> <span class="nb">u16</span> <span class="o">=</span> <span class="p">(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x0F00</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">);</span>

        <span class="k">for</span> <span class="n">i</span> <span class="k">in</span> <span class="mi">0</span><span class="o">..</span><span class="p">(</span><span class="n">Vx</span> <span class="o">+</span><span class="mi">1</span><span class="p">)</span> <span class="p">{</span>
            <span class="k">self</span><span class="py">.registers</span><span class="p">[</span><span class="n">i</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="o">=</span> <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.index_register</span> <span class="o">+</span> <span class="n">i</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">];</span>
        <span class="p">}</span>
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<p><strong>OP_ERR</strong> - Fallback opcode for errors</p>

<p>Functionality: Error-handling opcode for invalid opcodes.</p>

<p>Implementation Details: When an opcode does not match any of the known opcodes, this function is triggered. It prints an error message showing the invalid opcode.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code>    <span class="k">fn</span> <span class="nf">OP_ERR</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
        <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"[ERROR]: Opcode {} not valid"</span><span class="p">,</span> <span class="k">self</span><span class="py">.op_code</span><span class="p">);</span> 
        <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
            <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Ran opcode: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
        <span class="p">}</span>
    <span class="p">}</span>
</code></pre></div></div>

<h1 id="function-pointer-table">Function Pointer Table</h1>

<p>One of the unique characteristics of the CHIP-8 instruction set is that it is not strictly linear.</p>

<p>Some opcodes require multiple levels of decoding. Rather than having a monolithic function to handle every possible opcode, it’s more efficient and maintainable to use tables (or jump tables). These tables store function pointers, pointing to the relevant opcode implementation.</p>

<p>This design not only makes the code cleaner but also improves opcode lookup times.</p>

<h2 id="table0-function">Table0 Function</h2>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">fn</span> <span class="nf">Table0</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
        <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Running table: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
    <span class="p">}</span>
    <span class="k">self</span><span class="py">.table0</span><span class="p">[(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x000F</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">](</span><span class="k">self</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: This function handles opcodes that begin with the hexadecimal 0.</p>

<p>Implementation Details: The opcode’s last nibble (4 bits) is extracted and used as an index to look up the corresponding function in the table0 array. This function pointer is then invoked with the emulator’s current instance as its argument.</p>

<h2 id="table8-function">Table8 Function</h2>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">fn</span> <span class="nf">Table8</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
        <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Running table: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
    <span class="p">}</span>
    <span class="k">self</span><span class="py">.table8</span><span class="p">[(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x000F</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">](</span><span class="k">self</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: This function addresses opcodes that start with 8 and are followed by three more hexadecimal values, where the last nibble determines the exact operation (e.g., ADD, OR, AND).</p>

<p>Implementation Details: Similar to Table0, the last nibble of the opcode determines the exact function to call from the table8 array.</p>

<h2 id="tablee-function">TableE Function</h2>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">fn</span> <span class="nf">TableE</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
        <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Running table: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
    <span class="p">}</span>
    <span class="k">self</span><span class="py">.tableE</span><span class="p">[(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x000F</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">](</span><span class="k">self</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: Manages opcodes beginning with E.</p>

<p>Implementation Details: The function uses the opcode’s last nibble to find the corresponding function from the tableE array.</p>

<h2 id="tablef-function">TableF Function</h2>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">fn</span> <span class="nf">TableF</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">if</span> <span class="k">self</span><span class="py">.debug_mode</span> <span class="p">{</span>
        <span class="nd">eprintln!</span><span class="p">(</span><span class="s">"Running table: {}"</span><span class="p">,</span> <span class="nd">function_name!</span><span class="p">());</span>
    <span class="p">}</span>
    <span class="k">self</span><span class="py">.tableF</span><span class="p">[(</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0x00FF</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">](</span><span class="k">self</span><span class="p">);</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: A handler for opcodes that start with F. Unlike the previous tables, the distinguishing feature for opcodes managed by this table is the last two hexadecimal values (byte).</p>

<p>Implementation Details: The function extracts the opcode’s last byte and uses it to fetch the relevant function from the tableF array.</p>

<h1 id="fetch-decode-execute">Fetch, Decode, Execute</h1>

<p>The main cycle in a CHIP-8 emulator represents the heart of its operation. Each iteration of this cycle is broken in 3 parts: <strong>fetch</strong> an opcode, <strong>decode</strong> it, and then <strong>execute</strong> the corresponding instruction. Let’s dissect each part of the Cycle function to understand its role.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">pub</span> <span class="k">fn</span> <span class="nf">Cycle</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">)</span> <span class="p">{</span> <span class="o">...</span> <span class="p">}</span>
</code></pre></div></div>

<p>This function defines the main operational cycle of the emulator. It’s called repeatedly to ensure the CHIP-8 system remains functional.
Fetching the Opcode</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">self</span><span class="py">.op_code</span> <span class="o">=</span> <span class="p">((</span><span class="k">self</span><span class="py">.memory</span><span class="p">[</span><span class="k">self</span><span class="py">.program_counter</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span><span class="nf">.checked_shl</span><span class="p">(</span><span class="mi">8</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">))</span> <span class="p">|</span> <span class="k">self</span><span class="py">.memory</span><span class="p">[(</span><span class="k">self</span><span class="py">.program_counter</span> <span class="o">+</span> <span class="mi">1</span><span class="p">)</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">]</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">;</span>
</code></pre></div></div>

<p>Purpose: CHIP-8 opcodes are 2 bytes long. This section combines two consecutive bytes from the emulator’s memory to form a single opcode.</p>

<p>Implementation Details: The opcode is constructed by shifting the first byte to the left by 8 bits and then performing a bitwise OR with the second byte. This essentially merges the two bytes into one contiguous 16-bit opcode.</p>

<p><strong>Incrementing the Program Counter</strong></p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">self</span><span class="py">.program_counter</span> <span class="o">+=</span> <span class="mi">2</span><span class="p">;</span>
</code></pre></div></div>

<p>Purpose: The program counter points to the memory location of the next opcode to be executed. Since each opcode is 2 bytes long, the program counter needs to be incremented by 2 to point to the next instruction.</p>

<p>Implementation Details: A simple addition operation increments the program counter by two.</p>

<p><strong>Decoding and Executing the Opcode</strong></p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">self</span><span class="py">.table</span><span class="p">[((</span><span class="k">self</span><span class="py">.op_code</span> <span class="o">&amp;</span> <span class="mi">0xF000</span><span class="p">)</span><span class="nf">.checked_shr</span><span class="p">(</span><span class="mi">12</span><span class="p">)</span><span class="nf">.unwrap_or</span><span class="p">(</span><span class="mi">0</span><span class="p">))</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">](</span><span class="k">self</span><span class="p">);</span>
</code></pre></div></div>

<p>Purpose: Determines which instruction the fetched opcode represents and then executes that instruction.</p>

<p>Implementation Details:
The most significant nibble (the first 4 bits) of the opcode is extracted. This value is then used as an index to fetch the corresponding function pointer from the table array.
The function pointer (which points to an opcode-handling function) is then invoked.</p>

<p><strong>Decrementing the Delay Timer</strong></p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">if</span> <span class="p">(</span><span class="k">self</span><span class="py">.delay_timer</span> <span class="o">&gt;</span> <span class="mi">0</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">self</span><span class="py">.delay_timer</span> <span class="o">-=</span> <span class="mi">1</span><span class="p">;</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: CHIP-8 has a delay timer that counts down at 60Hz when set to a non-zero value. When this timer reaches zero, it stops counting down.</p>

<p>Implementation Details: If the delay timer is greater than 0, it’s decremented by 1.</p>

<p><strong>Decrementing the Sound Timer</strong></p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">if</span> <span class="p">(</span><span class="k">self</span><span class="py">.sound_timer</span> <span class="o">&gt;</span> <span class="mi">0</span><span class="p">)</span> <span class="p">{</span>
    <span class="k">self</span><span class="py">.sound_timer</span> <span class="o">-=</span> <span class="mi">1</span><span class="p">;</span>
<span class="p">}</span>
</code></pre></div></div>

<p>Purpose: The CHIP-8 system also features a sound timer. When this timer is non-zero, a beep sounds, counting down at the same 60Hz frequency.</p>

<p>Implementation Details: Similar to the delay timer, if the sound timer’s value is above 0, it gets decremented by 1.</p>

<h1 id="results">Results</h1>

<style>
    .image-gallery {
        display: flex;
        flex-wrap: wrap;
        gap: 15px;  /* Adjust this for the minimal space between images */
        justify-content: space-between;
        align-items: flex-start;
        width: calc(100% + 20vw); /* Extend beyond parent width */
        margin: 0 -10vw; /* Adjust this value to offset the extended width */
        margin-top: 30px;
        margin-bottom: 30px;
    }

    .image-gallery .image-item {
        flex-grow: 1;
        min-width: 40%;  /* Ensure image is at least 60% of its original size */
        box-sizing: border-box;
    }

    .image-gallery .image-item:nth-child(6n+1),
    .image-gallery .image-item:nth-child(6n+2) {
        flex-basis: calc(50% - 1px);  /* for 2 items in the row */
    }

    .image-gallery .image-item:nth-child(6n+3),
    .image-gallery .image-item:nth-child(6n+4),
    .image-gallery .image-item:nth-child(6n+5) {
        flex-basis: calc(33.33% - 1px);  /* for 3 items in the row */
    }

    .image-gallery .image-item a {
        display: block;
        text-align: center;
        text-decoration: none;
        color: #777;
        width: 100%;
    }

    .image-gallery .image-item a img {
        max-width: 100%;
        height: auto;
        display: block;
    }
</style>

<div class="image-gallery">

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/hello-ss.webp" title="hello-ss">
                    <img src="/assets/posts/chip8/hello-ss.webp" alt="hello-ss" title="hello-ss" />
                </a>
            </div>
        
    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/ibm-logo-ss.webp" title="ibm-logo-ss">
                    <img src="/assets/posts/chip8/ibm-logo-ss.webp" alt="ibm-logo-ss" title="ibm-logo-ss" />
                </a>
            </div>
        
    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/maze-ss.webp" title="maze-ss">
                    <img src="/assets/posts/chip8/maze-ss.webp" alt="maze-ss" title="maze-ss" />
                </a>
            </div>
        
    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/opcode-test-ss.webp" title="opcode-test-ss">
                    <img src="/assets/posts/chip8/opcode-test-ss.webp" alt="opcode-test-ss" title="opcode-test-ss" />
                </a>
            </div>
        
    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/plane-ss.webp" title="plane-ss">
                    <img src="/assets/posts/chip8/plane-ss.webp" alt="plane-ss" title="plane-ss" />
                </a>
            </div>
        
    

    
        
            
            
            <div class="image-item">
                <a href="/assets/posts/chip8/sqrt-ss.webp" title="sqrt-ss">
                    <img src="/assets/posts/chip8/sqrt-ss.webp" alt="sqrt-ss" title="sqrt-ss" />
                </a>
            </div>
        
    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

    

</div>

<h1 id="references--acknowledgments">References &amp; Acknowledgments</h1>

<p>When coding this emulator, I was around 15 years old. I took heavy inspiration from <a href="https://austinmorlan.com/posts/chip8_emulator/">this awesome guide</a> by Austin Morlan.</p>

<p>While the Rust code is 100% mine, his C++ code was a big inspiration while creating both the program and this writeup.</p>

<p>Make sure to checkout the code <a href="https://github.com/Ferryistaken/CHIP8-rs">here</a>.</p>

    </div>
