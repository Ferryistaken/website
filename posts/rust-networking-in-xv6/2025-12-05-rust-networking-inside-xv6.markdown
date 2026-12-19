---
layout: post
title: "Rust Networking for xv6"
date: 2025-12-05T10:59:13Z
tags: [linux, os, hardware]
description: Writing the networking stack for xv6 in Rust
words: 5703
raw: true
---

<div>
      <ul><li><a href="#intro">Intro</a></li><li><a href="#e1000-xv6-driver-layer">e1000 xv6 Driver layer</a><ul><li><a href="#init-e1000">Init e1000</a></li><li><a href="#transmit-frame">Transmit frame</a></li><li><a href="#read-frame">Read frame</a></li><li><a href="#handle-interrupt">Handle Interrupt</a></li></ul></li><li><a href="#os-layer">OS Layer</a><ul><li><a href="#manual-networking">“Manual” Networking</a></li><li><a href="#the-smoltcp-crate">The smoltcp crate</a></li></ul></li><li><a href="#os-syscall-layer">OS Syscall Layer</a><ul><li><a href="#c-side">C Side</a></li><li><a href="#rust-side">Rust Side</a></li></ul></li><li><a href="#testing--conclusion">Testing &amp; Conclusion</a></li><li><a href="#code--patch">Code &amp; Patch</a><ul><li><a href="#thanks--acknowledgements">Thanks &amp; Acknowledgements</a></li></ul></li></ul></li></ul>
      <h1 id="intro">Intro</h1>

<p>In my <a href="/rust-inside-xv6/">previous post</a> I explained how to compile and link Rust modules for the x86 target, showing how to print a simple message from rust to the xv6 console.</p>

<p>In this guide I will expand on the framework explained above, implementing interrupt-driven networking with a single TCP socket (similar to *BSD) in the xv6 kernel, fully written in Rust, using the Intel e1000 network card.</p>

<p>On top of this, this project is built on the <a href="https://github.com/mit-pdos/xv6-public">public xv6 source</a> (instead of my school’s private xv6 fork) meaning that I can show the <a href="https://github.com/Ferryistaken/xv6-public">full repo</a>.</p>

<p>I will then show this functionality by telling ChatGPT 5.1 what syscalls it has access to and making it write a userspace HTTP server.</p>

<h1 id="e1000-xv6-driver-layer">e1000 xv6 Driver layer</h1>

<p>There are a lot of <a href="https://xiayingp.gitbook.io/build_a_os/labs/lab-10-networking-part-1">great guides</a> explaining how the e1000 works and how to interface to it in xv6.</p>

<p>On a very basic level:</p>
<ul>
  <li>You first <strong>initialize</strong> the card by sending it a series of numbers over PCI.
    <ul>
      <li>On the internet you’ll find <a href="https://courses.cs.washington.edu/courses/cse451/16au/readings/e1000.pdf">very extensive docs</a> explaining exactly what everything does, but ChatGPT does a good job at making it so that you don’t have to read through function codes.</li>
    </ul>
  </li>
  <li>When the e1000 NIC <strong>receives</strong> a packet, it writes it to a circular buffer and generates an interrupt</li>
  <li>When you want to <strong>transmit</strong> a packet, you write a packet to a separate circular buffer and set a flag.</li>
</ul>

<p>The kernel should therefore map these buffers into memory and then use MMIO to read and write to the network card.</p>

<p><img src="/assets/posts/xv6-networking/ring_buffer.png" alt="ring_buffer" /></p>
<blockquote>
  <p><em>From the docs linked above</em></p>
</blockquote>

<p>How I chose to implement this was by having four main functions:</p>

<ol>
  <li><code class="language-plaintext highlighter-rouge">e1000_init(void)</code>
    <ul>
      <li>Reads card, maps memory, sends codes to set the card in the right mode.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">e1000_tx(data, len)</code>
    <ul>
      <li>Given ethernet frames (and its length), write packets to the circular buffer.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">e1000_rx_poll(buf, len)</code>
    <ul>
      <li>Check the NIC RX ring, if we received a packet, read it into buf.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">e1000_intr(void)</code>
    <ul>
      <li>The interrupt handler, when we receive an interrupt, pass control to the Rust handler.</li>
    </ul>
  </li>
</ol>

<h2 id="init-e1000">Init e1000</h2>
<div class="language-c highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="kt">void</span>
<span class="nf">e1000_init</span><span class="p">(</span><span class="kt">void</span><span class="p">)</span>
<span class="p">{</span>
  <span class="n">ioapicenable</span><span class="p">(</span><span class="n">IRQ_E1000</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">uint</span> <span class="n">bus</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">uint</span> <span class="n">slot</span> <span class="o">=</span> <span class="mi">3</span><span class="p">;</span>

  <span class="n">uint</span> <span class="n">bar0</span> <span class="o">=</span> <span class="n">pci_config_read32</span><span class="p">(</span><span class="n">bus</span><span class="p">,</span> <span class="n">slot</span><span class="p">,</span> <span class="mi">0</span><span class="p">,</span> <span class="mh">0x10</span><span class="p">);</span>
  <span class="n">uint</span> <span class="n">mmio_pa</span> <span class="o">=</span> <span class="n">bar0</span> <span class="o">&amp;</span> <span class="o">~</span><span class="mh">0xF</span><span class="p">;</span>

  <span class="n">uint</span> <span class="n">pa_page</span> <span class="o">=</span> <span class="n">mmio_pa</span> <span class="o">&amp;</span> <span class="o">~</span><span class="p">(</span><span class="n">PGSIZE</span> <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
  <span class="kt">void</span> <span class="o">*</span><span class="n">va_page</span> <span class="o">=</span> <span class="p">(</span><span class="kt">void</span><span class="o">*</span><span class="p">)</span><span class="n">P2V</span><span class="p">(</span><span class="n">pa_page</span><span class="p">);</span>
  <span class="n">uint</span> <span class="n">mmio_size</span> <span class="o">=</span> <span class="mh">0x4000</span><span class="p">;</span> <span class="c1">// 4 pages</span>

  <span class="kt">int</span> <span class="n">perm</span> <span class="o">=</span> <span class="n">PTE_W</span> <span class="o">|</span> <span class="n">PTE_P</span><span class="p">;</span>

  <span class="k">if</span><span class="p">(</span><span class="n">mappages</span><span class="p">(</span><span class="n">kpgdir</span><span class="p">,</span> <span class="n">va_page</span><span class="p">,</span> <span class="n">mmio_size</span><span class="p">,</span> <span class="n">pa_page</span><span class="p">,</span> <span class="n">perm</span><span class="p">)</span> <span class="o">&lt;</span> <span class="mi">0</span><span class="p">){</span>
    <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: mappages failed for mmio_pa=0x%x</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">mmio_pa</span><span class="p">);</span>
    <span class="k">return</span><span class="p">;</span>
  <span class="p">}</span>

  <span class="c1">// Reload CR3 so CPU picks up new mapping</span>
  <span class="n">lcr3</span><span class="p">(</span><span class="n">V2P</span><span class="p">(</span><span class="n">kpgdir</span><span class="p">));</span>

  <span class="n">e1000_regs</span> <span class="o">=</span> <span class="p">(</span><span class="k">volatile</span> <span class="n">uint</span> <span class="o">*</span><span class="p">)</span><span class="n">P2V</span><span class="p">(</span><span class="n">mmio_pa</span><span class="p">);</span>
  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: BAR0=0x%x mmio_pa=0x%x regs=%p</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">bar0</span><span class="p">,</span> <span class="n">mmio_pa</span><span class="p">,</span> <span class="n">e1000_regs</span><span class="p">);</span>

  <span class="n">uint</span> <span class="n">status</span> <span class="o">=</span> <span class="n">e1000_read_reg</span><span class="p">(</span><span class="n">E1000_STATUS</span><span class="p">);</span>
  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: status=0x%x</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">status</span><span class="p">);</span>

  <span class="c1">// Enable bus mastering + memory space on the PCI device</span>
  <span class="n">uint</span> <span class="n">cmd</span> <span class="o">=</span> <span class="n">pci_config_read32</span><span class="p">(</span><span class="n">bus</span><span class="p">,</span> <span class="n">slot</span><span class="p">,</span> <span class="mi">0</span><span class="p">,</span> <span class="mh">0x04</span><span class="p">);</span>
  <span class="n">ushort</span> <span class="n">cmd_lo</span> <span class="o">=</span> <span class="n">cmd</span> <span class="o">&amp;</span> <span class="mh">0xFFFF</span><span class="p">;</span>

  <span class="c1">// Bit 1 = Memory Space Enable, Bit 2 = Bus Master Enable</span>
  <span class="n">cmd_lo</span> <span class="o">|=</span> <span class="mh">0x0002</span><span class="p">;</span> <span class="c1">// MSE</span>
  <span class="n">cmd_lo</span> <span class="o">|=</span> <span class="mh">0x0004</span><span class="p">;</span> <span class="c1">// BME</span>

  <span class="n">cmd</span> <span class="o">=</span> <span class="p">(</span><span class="n">cmd</span> <span class="o">&amp;</span> <span class="mh">0xFFFF0000</span><span class="p">)</span> <span class="o">|</span> <span class="n">cmd_lo</span><span class="p">;</span>
  <span class="n">pci_config_write32</span><span class="p">(</span><span class="n">bus</span><span class="p">,</span> <span class="n">slot</span><span class="p">,</span> <span class="mi">0</span><span class="p">,</span> <span class="mh">0x04</span><span class="p">,</span> <span class="n">cmd</span><span class="p">);</span>

  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: PCI CMD=0x%x</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">cmd_lo</span><span class="p">);</span>

  <span class="c1">// Init TX ring</span>
  <span class="kt">int</span> <span class="n">i</span><span class="p">;</span>
  <span class="k">for</span><span class="p">(</span><span class="n">i</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span> <span class="n">i</span> <span class="o">&lt;</span> <span class="n">TX_RING_SIZE</span><span class="p">;</span> <span class="n">i</span><span class="o">++</span><span class="p">){</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">addr_lo</span> <span class="o">=</span> <span class="n">V2P</span><span class="p">(</span><span class="n">tx_bufs</span><span class="p">[</span><span class="n">i</span><span class="p">]);</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">addr_hi</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">length</span>  <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">cso</span>     <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">cmd</span>     <span class="o">=</span> <span class="n">E1000_TXD_CMD_RS</span> <span class="o">|</span> <span class="n">E1000_TXD_CMD_IFCS</span><span class="p">;</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">status</span>  <span class="o">=</span> <span class="n">E1000_TXD_STAT_DD</span><span class="p">;</span>  <span class="c1">// mark free</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">css</span>     <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">tx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">special</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="p">}</span>

  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDBAL</span><span class="p">,</span> <span class="n">V2P</span><span class="p">(</span><span class="n">tx_ring</span><span class="p">));</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDBAH</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDLEN</span><span class="p">,</span> <span class="k">sizeof</span><span class="p">(</span><span class="n">tx_ring</span><span class="p">));</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDH</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDT</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">tx_tail</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

  <span class="c1">// Init RX ring</span>
  <span class="k">for</span><span class="p">(</span><span class="n">i</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span> <span class="n">i</span> <span class="o">&lt;</span> <span class="n">RX_RING_SIZE</span><span class="p">;</span> <span class="n">i</span><span class="o">++</span><span class="p">){</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">addr_lo</span> <span class="o">=</span> <span class="n">V2P</span><span class="p">(</span><span class="n">rx_bufs</span><span class="p">[</span><span class="n">i</span><span class="p">]);</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">addr_hi</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">length</span>  <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">csum</span>    <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">status</span>  <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>   <span class="c1">// owned by NIC</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">errors</span>  <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
    <span class="n">rx_ring</span><span class="p">[</span><span class="n">i</span><span class="p">].</span><span class="n">special</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="p">}</span>

  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDBAL</span><span class="p">,</span> <span class="n">V2P</span><span class="p">(</span><span class="n">rx_ring</span><span class="p">));</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDBAH</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDLEN</span><span class="p">,</span> <span class="k">sizeof</span><span class="p">(</span><span class="n">rx_ring</span><span class="p">));</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDH</span><span class="p">,</span> <span class="mi">0</span><span class="p">);</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDT</span><span class="p">,</span> <span class="n">RX_RING_SIZE</span> <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
  <span class="n">rx_next</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

  <span class="c1">// 5) Configure transmit control</span>
  <span class="n">uint</span> <span class="n">tctl</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">tctl</span> <span class="o">|=</span> <span class="n">E1000_TCTL_EN</span><span class="p">;</span>   <span class="c1">// enable TX</span>
  <span class="n">tctl</span> <span class="o">|=</span> <span class="n">E1000_TCTL_PSP</span><span class="p">;</span>  <span class="c1">// pad short packets</span>
  <span class="n">tctl</span> <span class="o">|=</span> <span class="p">(</span><span class="mh">0x10</span> <span class="o">&lt;&lt;</span> <span class="n">E1000_TCTL_CT_SHIFT</span><span class="p">);</span>   <span class="c1">// collision threshold ~16</span>
  <span class="n">tctl</span> <span class="o">|=</span> <span class="p">(</span><span class="mh">0x40</span> <span class="o">&lt;&lt;</span> <span class="n">E1000_TCTL_COLD_SHIFT</span><span class="p">);</span> <span class="c1">// collision distance ~64</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TCTL</span><span class="p">,</span> <span class="n">tctl</span><span class="p">);</span>

  <span class="c1">// 6) Configure inter-packet gap</span>
  <span class="n">uint</span> <span class="n">tipg</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">tipg</span> <span class="o">|=</span> <span class="n">E1000_TIPG_IPGT</span><span class="p">;</span>
  <span class="n">tipg</span> <span class="o">|=</span> <span class="p">(</span><span class="n">E1000_TIPG_IPGR1</span> <span class="o">&lt;&lt;</span> <span class="n">E1000_TIPG_IPGR1_SHIFT</span><span class="p">);</span>
  <span class="n">tipg</span> <span class="o">|=</span> <span class="p">(</span><span class="n">E1000_TIPG_IPGR2</span> <span class="o">&lt;&lt;</span> <span class="n">E1000_TIPG_IPGR2_SHIFT</span><span class="p">);</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TIPG</span><span class="p">,</span> <span class="n">tipg</span><span class="p">);</span>

  <span class="c1">// 7) Configure receive control</span>
  <span class="n">uint</span> <span class="n">rctl</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_EN</span><span class="p">;</span>        <span class="c1">// enable RX</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_BAM</span><span class="p">;</span>       <span class="c1">// accept broadcast</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_UPE</span><span class="p">;</span>       <span class="c1">// accept all unicast</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_MPE</span><span class="p">;</span>       <span class="c1">// accept all multicast</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_SZ_2048</span><span class="p">;</span>   <span class="c1">// 2K buffers</span>
  <span class="n">rctl</span> <span class="o">|=</span> <span class="n">E1000_RCTL_SECRC</span><span class="p">;</span>     <span class="c1">// strip CRC</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RCTL</span><span class="p">,</span> <span class="n">rctl</span><span class="p">);</span>

  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_IMC</span><span class="p">,</span> <span class="mh">0xffffffff</span><span class="p">);</span>  <span class="c1">// mask all</span>
  <span class="p">(</span><span class="kt">void</span><span class="p">)</span><span class="n">e1000_read_reg</span><span class="p">(</span><span class="n">E1000_ICR</span><span class="p">);</span>         <span class="c1">// clear pending</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_IMS</span><span class="p">,</span>
                  <span class="n">E1000_IMS_RXT0</span> <span class="o">|</span>   <span class="c1">// RX timer / normal receive</span>
                  <span class="n">E1000_IMS_RXO</span>  <span class="o">|</span>   <span class="c1">// RX overrun (optional)</span>
                  <span class="n">E1000_IMS_RXDMT0</span> <span class="o">|</span> <span class="c1">// RX desc low watermark</span>
                  <span class="n">E1000_IMS_TXDW</span><span class="p">);</span>   <span class="c1">// TX descriptor write-back</span>

  <span class="c1">// debug: read back RCTL to confirm</span>
  <span class="n">uint</span> <span class="n">rctl_read</span> <span class="o">=</span> <span class="n">e1000_read_reg</span><span class="p">(</span><span class="n">E1000_RCTL</span><span class="p">);</span>
  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: RCTL=0x%x</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">rctl_read</span><span class="p">);</span>

  <span class="p">(</span><span class="kt">void</span><span class="p">)</span><span class="n">e1000_test_send</span><span class="p">;</span>
  <span class="c1">// e1000_test_send();  // optional</span>

  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: initialized</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>

  <span class="c1">// Initialize Rust+smoltcp stack now that NIC is ready.</span>
  <span class="n">rust_net_init</span><span class="p">();</span>
<span class="p">}</span>
</code></pre></div></div>

<h2 id="transmit-frame">Transmit frame</h2>
<div class="language-c highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="kt">int</span>
<span class="nf">e1000_tx</span><span class="p">(</span><span class="k">const</span> <span class="kt">void</span> <span class="o">*</span><span class="n">data</span><span class="p">,</span> <span class="kt">int</span> <span class="n">len</span><span class="p">)</span>
<span class="p">{</span>
  <span class="k">if</span><span class="p">(</span><span class="n">len</span> <span class="o">&lt;=</span> <span class="mi">0</span> <span class="o">||</span> <span class="n">len</span> <span class="o">&gt;</span> <span class="n">PKT_BUF_SIZE</span><span class="p">)</span>
    <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">;</span>

  <span class="kt">int</span> <span class="n">tdt</span> <span class="o">=</span> <span class="n">e1000_read_reg</span><span class="p">(</span><span class="n">E1000_TDT</span><span class="p">);</span>
  <span class="k">struct</span> <span class="n">e1000_tx_desc</span> <span class="o">*</span><span class="n">d</span> <span class="o">=</span> <span class="o">&amp;</span><span class="n">tx_ring</span><span class="p">[</span><span class="n">tdt</span><span class="p">];</span>

  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000_tx: tdt=%d status=0x%x</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">tdt</span><span class="p">,</span> <span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span><span class="p">);</span>

  <span class="k">if</span><span class="p">((</span><span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span> <span class="o">&amp;</span> <span class="n">E1000_TXD_STAT_DD</span><span class="p">)</span> <span class="o">==</span> <span class="mi">0</span><span class="p">){</span>
    <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000_tx: ring full at %d</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">tdt</span><span class="p">);</span>
    <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">;</span>
  <span class="p">}</span>

  <span class="n">memmove</span><span class="p">(</span><span class="n">tx_bufs</span><span class="p">[</span><span class="n">tdt</span><span class="p">],</span> <span class="n">data</span><span class="p">,</span> <span class="n">len</span><span class="p">);</span>

  <span class="n">d</span><span class="o">-&gt;</span><span class="n">length</span> <span class="o">=</span> <span class="n">len</span><span class="p">;</span>
  <span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">d</span><span class="o">-&gt;</span><span class="n">cmd</span> <span class="o">=</span> <span class="n">E1000_TXD_CMD_RS</span> <span class="o">|</span> <span class="n">E1000_TXD_CMD_EOP</span> <span class="o">|</span> <span class="n">E1000_TXD_CMD_IFCS</span><span class="p">;</span>

  <span class="n">tdt</span> <span class="o">=</span> <span class="p">(</span><span class="n">tdt</span> <span class="o">+</span> <span class="mi">1</span><span class="p">)</span> <span class="o">%</span> <span class="n">TX_RING_SIZE</span><span class="p">;</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_TDT</span><span class="p">,</span> <span class="n">tdt</span><span class="p">);</span>

  <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000_tx: queued len=%d new TDT=%d</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">len</span><span class="p">,</span> <span class="n">tdt</span><span class="p">);</span>
  <span class="k">return</span> <span class="mi">0</span><span class="p">;</span>
<span class="p">}</span>
</code></pre></div></div>

<h2 id="read-frame">Read frame</h2>
<div class="language-c highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="kt">int</span>
<span class="nf">e1000_rx_poll</span><span class="p">(</span><span class="n">uchar</span> <span class="o">*</span><span class="n">buf</span><span class="p">,</span> <span class="kt">int</span> <span class="n">maxlen</span><span class="p">)</span>
<span class="p">{</span>
  <span class="k">struct</span> <span class="n">e1000_rx_desc</span> <span class="o">*</span><span class="n">d</span> <span class="o">=</span> <span class="o">&amp;</span><span class="n">rx_ring</span><span class="p">[</span><span class="n">rx_next</span><span class="p">];</span>

  <span class="k">if</span><span class="p">((</span><span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span> <span class="o">&amp;</span> <span class="n">E1000_RXD_STAT_DD</span><span class="p">)</span> <span class="o">==</span> <span class="mi">0</span><span class="p">)</span>
    <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">;</span>

  <span class="kt">int</span> <span class="n">n</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

  <span class="k">if</span><span class="p">((</span><span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span> <span class="o">&amp;</span> <span class="n">E1000_RXD_STAT_EOP</span><span class="p">)</span> <span class="o">==</span> <span class="mi">0</span><span class="p">){</span>
    <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: RX fragment, dropping (len=%d status=0x%x)</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span>
                  <span class="n">d</span><span class="o">-&gt;</span><span class="n">length</span><span class="p">,</span> <span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span><span class="p">);</span>
    <span class="c1">// n stays 0 -&gt; caller won't use this packet</span>
    <span class="k">goto</span> <span class="n">rearm</span><span class="p">;</span>
  <span class="p">}</span>

  <span class="n">n</span> <span class="o">=</span> <span class="n">d</span><span class="o">-&gt;</span><span class="n">length</span><span class="p">;</span>
  <span class="k">if</span><span class="p">(</span><span class="n">n</span> <span class="o">&gt;</span> <span class="n">maxlen</span><span class="p">)</span>
    <span class="n">n</span> <span class="o">=</span> <span class="n">maxlen</span><span class="p">;</span>

  <span class="n">memmove</span><span class="p">(</span><span class="n">buf</span><span class="p">,</span> <span class="n">rx_bufs</span><span class="p">[</span><span class="n">rx_next</span><span class="p">],</span> <span class="n">n</span><span class="p">);</span>

<span class="nl">rearm:</span>
  <span class="n">d</span><span class="o">-&gt;</span><span class="n">status</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
  <span class="n">d</span><span class="o">-&gt;</span><span class="n">errors</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

  <span class="n">rx_next</span> <span class="o">=</span> <span class="p">(</span><span class="n">rx_next</span> <span class="o">+</span> <span class="mi">1</span><span class="p">)</span> <span class="o">%</span> <span class="n">RX_RING_SIZE</span><span class="p">;</span>
  <span class="kt">int</span> <span class="n">rdt</span> <span class="o">=</span> <span class="p">(</span><span class="n">rx_next</span> <span class="o">+</span> <span class="n">RX_RING_SIZE</span> <span class="o">-</span> <span class="mi">1</span><span class="p">)</span> <span class="o">%</span> <span class="n">RX_RING_SIZE</span><span class="p">;</span>
  <span class="n">e1000_write_reg</span><span class="p">(</span><span class="n">E1000_RDT</span><span class="p">,</span> <span class="n">rdt</span><span class="p">);</span>

  <span class="k">return</span> <span class="n">n</span><span class="p">;</span>
<span class="p">}</span>
</code></pre></div></div>

<h2 id="handle-interrupt">Handle Interrupt</h2>
<div class="language-c highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="kt">void</span>
<span class="nf">e1000_intr</span><span class="p">(</span><span class="kt">void</span><span class="p">)</span>
<span class="p">{</span>
  <span class="n">uint</span> <span class="n">icr</span> <span class="o">=</span> <span class="n">e1000_read_reg</span><span class="p">(</span><span class="n">E1000_ICR</span><span class="p">);</span>

  <span class="k">if</span><span class="p">(</span><span class="n">icr</span> <span class="o">==</span> <span class="mi">0</span><span class="p">)</span>
    <span class="k">return</span><span class="p">;</span>

  <span class="c1">// RX-related interrupt?</span>
  <span class="k">if</span><span class="p">(</span><span class="n">icr</span> <span class="o">&amp;</span> <span class="p">(</span><span class="n">E1000_ICR_RXT0</span> <span class="o">|</span> <span class="n">E1000_ICR_RXDMT0</span> <span class="o">|</span> <span class="n">E1000_ICR_RXO</span><span class="p">)){</span>
    <span class="c1">// Let Rust+smoltcp pull packets with e1000_rx_poll() and handle them.</span>
    <span class="n">cprintf</span><span class="p">(</span><span class="s">"handling packet in rust</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>
    <span class="n">rust_net_poll</span><span class="p">();</span>
  <span class="p">}</span>

  <span class="k">if</span><span class="p">(</span><span class="n">icr</span> <span class="o">&amp;</span> <span class="n">E1000_ICR_TXDW</span><span class="p">){</span>
    <span class="n">cprintf</span><span class="p">(</span><span class="s">"e1000: TXDW</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>
  <span class="p">}</span>

  <span class="p">(</span><span class="kt">void</span><span class="p">)</span><span class="n">e1000_debug_dump</span><span class="p">;</span>
<span class="p">}</span>
</code></pre></div></div>

<h1 id="os-layer">OS Layer</h1>
<h2 id="manual-networking">“Manual” Networking</h2>

<p>I started the project by implementing my own TCP/IP stack, however I realized early on that it would have involved writing hundreds of lines of code handling every specific IP protocols that I wanted (ICMP, HTTP, just to name a few) by reading their spec and manually creating all the specific packets, and I have no interest in doing so right now, given that this is an OS-focused project.</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="cd">/// Inside the interrupt handler</span>
<span class="o">...</span>
    <span class="k">match</span> <span class="n">ethertype</span> <span class="p">{</span>
        <span class="mi">0x0806</span> <span class="k">=&gt;</span> <span class="p">{</span>
            <span class="c1">// ARP</span>
            <span class="k">unsafe</span> <span class="p">{</span> <span class="nf">puts_const</span><span class="p">(</span><span class="s">b"rust_net_rx: ARP frame</span><span class="se">\n\0</span><span class="s">"</span><span class="p">)</span> <span class="p">};</span>
            <span class="nf">arp_rx</span><span class="p">(</span><span class="n">payload</span><span class="p">,</span> <span class="n">src</span><span class="p">,</span> <span class="n">dst</span><span class="p">);</span>
        <span class="p">}</span>
        <span class="mi">0x0800</span> <span class="k">=&gt;</span> <span class="p">{</span>
            <span class="c1">// IPv4</span>
            <span class="k">unsafe</span> <span class="p">{</span> <span class="nf">puts_const</span><span class="p">(</span><span class="s">b"rust_net_rx: IPv4 frame</span><span class="se">\n\0</span><span class="s">"</span><span class="p">)</span> <span class="p">};</span>
            <span class="nf">ipv4_rx</span><span class="p">(</span><span class="n">payload</span><span class="p">,</span> <span class="n">src</span><span class="p">,</span> <span class="n">dst</span><span class="p">);</span>
        <span class="p">}</span>
        <span class="n">_</span> <span class="k">=&gt;</span> <span class="p">{</span>
            <span class="c1">// unsupported ethertype, drop silently for now</span>
        <span class="p">}</span>
<span class="o">...</span>

<span class="cd">/// Example of a ~120loc function just to handle basic ARP packets.</span>
<span class="cd">/// Most of the funciton is just manually building the correct buffers.</span>
<span class="k">fn</span> <span class="nf">arp_rx</span><span class="p">(</span><span class="n">payload</span><span class="p">:</span> <span class="o">&amp;</span><span class="p">[</span><span class="nb">u8</span><span class="p">],</span> <span class="n">src_mac</span><span class="p">:</span> <span class="o">&amp;</span><span class="p">[</span><span class="nb">u8</span><span class="p">],</span> <span class="n">_dst_mac</span><span class="p">:</span> <span class="o">&amp;</span><span class="p">[</span><span class="nb">u8</span><span class="p">])</span> <span class="p">{</span>
    <span class="c1">// We assume Ethernet/IPv4 ARP, which is 28 bytes minimum.</span>
    <span class="k">if</span> <span class="n">payload</span><span class="nf">.len</span><span class="p">()</span> <span class="o">&lt;</span> <span class="mi">28</span> <span class="p">||</span> <span class="n">src_mac</span><span class="nf">.len</span><span class="p">()</span> <span class="o">&lt;</span> <span class="mi">6</span> <span class="p">{</span>
        <span class="k">return</span><span class="p">;</span>
    <span class="p">}</span>

    <span class="k">let</span> <span class="n">htype</span> <span class="o">=</span> <span class="nn">u16</span><span class="p">::</span><span class="nf">from_be_bytes</span><span class="p">([</span><span class="n">payload</span><span class="p">[</span><span class="mi">0</span><span class="p">],</span> <span class="n">payload</span><span class="p">[</span><span class="mi">1</span><span class="p">]]);</span>
    <span class="k">let</span> <span class="n">ptype</span> <span class="o">=</span> <span class="nn">u16</span><span class="p">::</span><span class="nf">from_be_bytes</span><span class="p">([</span><span class="n">payload</span><span class="p">[</span><span class="mi">2</span><span class="p">],</span> <span class="n">payload</span><span class="p">[</span><span class="mi">3</span><span class="p">]]);</span>
    <span class="k">let</span> <span class="n">hlen</span>  <span class="o">=</span> <span class="n">payload</span><span class="p">[</span><span class="mi">4</span><span class="p">];</span>
    <span class="k">let</span> <span class="n">plen</span>  <span class="o">=</span> <span class="n">payload</span><span class="p">[</span><span class="mi">5</span><span class="p">];</span>
    <span class="k">let</span> <span class="n">oper</span>  <span class="o">=</span> <span class="nn">u16</span><span class="p">::</span><span class="nf">from_be_bytes</span><span class="p">([</span><span class="n">payload</span><span class="p">[</span><span class="mi">6</span><span class="p">],</span> <span class="n">payload</span><span class="p">[</span><span class="mi">7</span><span class="p">]]);</span>

    <span class="c1">// Only handle Ethernet (1) + IPv4 (0x0800), MAC len 6, IP len 4</span>
    <span class="k">if</span> <span class="n">htype</span> <span class="o">!=</span> <span class="mi">1</span> <span class="p">||</span> <span class="n">ptype</span> <span class="o">!=</span> <span class="mi">0x0800</span> <span class="p">||</span> <span class="n">hlen</span> <span class="o">!=</span> <span class="mi">6</span> <span class="p">||</span> <span class="n">plen</span> <span class="o">!=</span> <span class="mi">4</span> <span class="p">{</span>
        <span class="k">return</span><span class="p">;</span>
    <span class="p">}</span>

    <span class="c1">// Layout:</span>
    <span class="c1">// [ 8..14 ] sender hw</span>
    <span class="c1">// [14..18] sender IP</span>
    <span class="c1">// [18..24] target hw</span>
    <span class="c1">// [24..28] target IP</span>
    <span class="k">let</span> <span class="n">sha</span> <span class="o">=</span> <span class="o">&amp;</span><span class="n">payload</span><span class="p">[</span><span class="mi">8</span><span class="o">..</span><span class="mi">14</span><span class="p">];</span>   <span class="c1">// sender MAC</span>
    <span class="k">let</span> <span class="n">spa</span> <span class="o">=</span> <span class="o">&amp;</span><span class="n">payload</span><span class="p">[</span><span class="mi">14</span><span class="o">..</span><span class="mi">18</span><span class="p">];</span>  <span class="c1">// sender IP</span>
    <span class="k">let</span> <span class="n">tpa</span> <span class="o">=</span> <span class="o">&amp;</span><span class="n">payload</span><span class="p">[</span><span class="mi">24</span><span class="o">..</span><span class="mi">28</span><span class="p">];</span>  <span class="c1">// target IP</span>
<span class="o">...</span>
</code></pre></div></div>
<blockquote>
  <p><em>Snippet of what the could would have looked like was I to implement everything by myself. Hopefully you can see how this isn’t aligned with the scope of this project.</em></p>
</blockquote>

<h2 id="the-smoltcp-crate">The smoltcp crate</h2>

<p>After some research I came across <a href="https://github.com/smoltcp-rs/smoltcp"><code class="language-plaintext highlighter-rouge">smoltcp</code></a>, a <em>“standalone, event-driven TCP/IP stack that is designed for bare-metal, real-time systems”</em>. Very importantly, this crate compiles with <code class="language-plaintext highlighter-rouge">no_std</code>, making it an excellent choice for xv6 development.</p>

<p>The simplicity of this crate is what drew me to it. A <a href="https://docs.rs/smoltcp/latest/smoltcp/phy/trait.Device.html"><code class="language-plaintext highlighter-rouge">Device</code></a> only needs to implement <code class="language-plaintext highlighter-rouge">receive</code>, <code class="language-plaintext highlighter-rouge">transmit</code>, and <code class="language-plaintext highlighter-rouge">capabilities</code>. With these three methods done (which are really only 2, since capabilities is just a way to describe the device’s capabilities.), we basically have a fully functional TCP/IP stack. For my <code class="language-plaintext highlighter-rouge">xv6</code> e1000 driver, these implementations looked like:</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">impl</span> <span class="n">Device</span> <span class="k">for</span> <span class="n">Xv6Device</span> <span class="p">{</span>
    <span class="k">type</span> <span class="n">RxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="o">=</span> <span class="n">Xv6RxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="k">where</span> <span class="k">Self</span><span class="p">:</span> <span class="nv">'a</span><span class="p">;</span>
    <span class="k">type</span> <span class="n">TxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="o">=</span> <span class="n">Xv6TxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="k">where</span> <span class="k">Self</span><span class="p">:</span> <span class="nv">'a</span><span class="p">;</span>

    <span class="k">fn</span> <span class="nf">capabilities</span><span class="p">(</span><span class="o">&amp;</span><span class="k">self</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="n">DeviceCapabilities</span> <span class="p">{</span>
        <span class="k">let</span> <span class="k">mut</span> <span class="n">caps</span> <span class="o">=</span> <span class="nn">DeviceCapabilities</span><span class="p">::</span><span class="nf">default</span><span class="p">();</span>
        <span class="n">caps</span><span class="py">.medium</span> <span class="o">=</span> <span class="nn">Medium</span><span class="p">::</span><span class="n">Ethernet</span><span class="p">;</span>
        <span class="n">caps</span><span class="py">.max_transmission_unit</span> <span class="o">=</span> <span class="n">MAX_FRAME_SIZE</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">;</span>
        <span class="n">caps</span>
    <span class="p">}</span>

    <span class="k">fn</span> <span class="nf">receive</span><span class="p">(</span>
        <span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">,</span>
        <span class="n">_timestamp</span><span class="p">:</span> <span class="n">Instant</span><span class="p">,</span>
    <span class="p">)</span> <span class="k">-&gt;</span> <span class="nb">Option</span><span class="o">&lt;</span><span class="p">(</span><span class="k">Self</span><span class="p">::</span><span class="n">RxToken</span><span class="o">&lt;</span><span class="nv">'_</span><span class="o">&gt;</span><span class="p">,</span> <span class="k">Self</span><span class="p">::</span><span class="n">TxToken</span><span class="o">&lt;</span><span class="nv">'_</span><span class="o">&gt;</span><span class="p">)</span><span class="o">&gt;</span> <span class="p">{</span>
        <span class="k">unsafe</span> <span class="p">{</span> <span class="nf">puts_const</span><span class="p">(</span><span class="s">b"rust: smoltcp receive() got frame</span><span class="se">\n\0</span><span class="s">"</span><span class="p">);</span> <span class="p">}</span>

        <span class="k">self</span><span class="py">.rx_len</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>
        <span class="c1">// ↓ C function</span>
        <span class="k">let</span> <span class="n">n</span> <span class="o">=</span> <span class="k">unsafe</span> <span class="p">{</span> <span class="nf">e1000_rx_poll</span><span class="p">(</span><span class="k">self</span><span class="py">.rx_buf</span><span class="nf">.as_mut_ptr</span><span class="p">(),</span> <span class="n">MAX_FRAME_SIZE</span> <span class="k">as</span> <span class="nb">c_int</span><span class="p">)</span> <span class="p">};</span>
        <span class="k">if</span> <span class="n">n</span> <span class="o">&lt;=</span> <span class="mi">0</span> <span class="p">{</span>
            <span class="k">return</span> <span class="nb">None</span><span class="p">;</span>
        <span class="p">}</span>

        <span class="k">self</span><span class="py">.rx_len</span> <span class="o">=</span> <span class="n">n</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">;</span>
        <span class="k">let</span> <span class="n">rx</span> <span class="o">=</span> <span class="n">Xv6RxToken</span> <span class="p">{</span>
            <span class="n">buffer</span><span class="p">:</span> <span class="o">&amp;</span><span class="k">self</span><span class="py">.rx_buf</span><span class="p">[</span><span class="o">..</span><span class="k">self</span><span class="py">.rx_len</span><span class="p">],</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">tx</span> <span class="o">=</span> <span class="n">Xv6TxToken</span> <span class="p">{</span>
            <span class="n">buffer</span><span class="p">:</span> <span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="py">.tx_buf</span><span class="p">[</span><span class="o">..</span><span class="p">],</span>
        <span class="p">};</span>
        <span class="nf">Some</span><span class="p">((</span><span class="n">rx</span><span class="p">,</span> <span class="n">tx</span><span class="p">))</span>
    <span class="p">}</span>

    <span class="k">fn</span> <span class="nf">transmit</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="p">,</span> <span class="n">_timestamp</span><span class="p">:</span> <span class="n">Instant</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="nb">Option</span><span class="o">&lt;</span><span class="k">Self</span><span class="p">::</span><span class="n">TxToken</span><span class="o">&lt;</span><span class="nv">'_</span><span class="o">&gt;&gt;</span> <span class="p">{</span>
        <span class="k">unsafe</span> <span class="p">{</span> <span class="nf">puts_const</span><span class="p">(</span><span class="s">b"rust: smoltcp transmit() called</span><span class="se">\n\0</span><span class="s">"</span><span class="p">);</span> <span class="p">}</span>
        <span class="nf">Some</span><span class="p">(</span><span class="n">Xv6TxToken</span> <span class="p">{</span>
            <span class="n">buffer</span><span class="p">:</span> <span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="py">.tx_buf</span><span class="p">[</span><span class="o">..</span><span class="p">],</span>
        <span class="p">})</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="k">struct</span> <span class="n">Xv6Device</span> <span class="p">{</span>
    <span class="n">rx_buf</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="n">MAX_FRAME_SIZE</span><span class="p">],</span>
    <span class="n">rx_len</span><span class="p">:</span> <span class="nb">usize</span><span class="p">,</span>
    <span class="n">tx_buf</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="n">MAX_FRAME_SIZE</span><span class="p">],</span>
<span class="p">}</span>

<span class="k">impl</span> <span class="n">Xv6Device</span> <span class="p">{</span>
    <span class="k">const</span> <span class="k">fn</span> <span class="nf">new</span><span class="p">()</span> <span class="k">-&gt;</span> <span class="k">Self</span> <span class="p">{</span>
        <span class="k">Self</span> <span class="p">{</span>
            <span class="n">rx_buf</span><span class="p">:</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="n">MAX_FRAME_SIZE</span><span class="p">],</span>
            <span class="n">rx_len</span><span class="p">:</span> <span class="mi">0</span><span class="p">,</span>
            <span class="n">tx_buf</span><span class="p">:</span> <span class="p">[</span><span class="mi">0</span><span class="p">;</span> <span class="n">MAX_FRAME_SIZE</span><span class="p">],</span>
        <span class="p">}</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="k">struct</span> <span class="n">Xv6RxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="p">{</span>
    <span class="n">buffer</span><span class="p">:</span> <span class="o">&amp;</span><span class="nv">'a</span> <span class="p">[</span><span class="nb">u8</span><span class="p">],</span>
<span class="p">}</span>

<span class="k">struct</span> <span class="n">Xv6TxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="p">{</span>
    <span class="n">buffer</span><span class="p">:</span> <span class="o">&amp;</span><span class="nv">'a</span> <span class="k">mut</span> <span class="p">[</span><span class="nb">u8</span><span class="p">],</span>
<span class="p">}</span>

<span class="k">impl</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="n">RxToken</span> <span class="k">for</span> <span class="n">Xv6RxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="p">{</span>
    <span class="k">fn</span> <span class="n">consume</span><span class="o">&lt;</span><span class="n">R</span><span class="p">,</span> <span class="n">F</span><span class="o">&gt;</span><span class="p">(</span><span class="k">self</span><span class="p">,</span> <span class="n">f</span><span class="p">:</span> <span class="n">F</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="n">R</span>
    <span class="k">where</span>
        <span class="n">F</span><span class="p">:</span> <span class="nf">FnOnce</span><span class="p">(</span><span class="o">&amp;</span><span class="p">[</span><span class="nb">u8</span><span class="p">])</span> <span class="k">-&gt;</span> <span class="n">R</span><span class="p">,</span>
    <span class="p">{</span>
        <span class="nf">f</span><span class="p">(</span><span class="k">self</span><span class="py">.buffer</span><span class="p">)</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="k">impl</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="n">TxToken</span> <span class="k">for</span> <span class="n">Xv6TxToken</span><span class="o">&lt;</span><span class="nv">'a</span><span class="o">&gt;</span> <span class="p">{</span>
    <span class="k">fn</span> <span class="n">consume</span><span class="o">&lt;</span><span class="n">R</span><span class="p">,</span> <span class="n">F</span><span class="o">&gt;</span><span class="p">(</span><span class="k">self</span><span class="p">,</span> <span class="n">len</span><span class="p">:</span> <span class="nb">usize</span><span class="p">,</span> <span class="n">f</span><span class="p">:</span> <span class="n">F</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="n">R</span>
    <span class="k">where</span>
        <span class="n">F</span><span class="p">:</span> <span class="nf">FnOnce</span><span class="p">(</span><span class="o">&amp;</span><span class="k">mut</span> <span class="p">[</span><span class="nb">u8</span><span class="p">])</span> <span class="k">-&gt;</span> <span class="n">R</span><span class="p">,</span>
    <span class="p">{</span>
        <span class="k">let</span> <span class="n">slice</span> <span class="o">=</span> <span class="o">&amp;</span><span class="k">mut</span> <span class="k">self</span><span class="py">.buffer</span><span class="p">[</span><span class="o">..</span><span class="n">len</span><span class="p">];</span>
        <span class="k">let</span> <span class="n">result</span> <span class="o">=</span> <span class="nf">f</span><span class="p">(</span><span class="n">slice</span><span class="p">);</span>

        <span class="k">unsafe</span> <span class="p">{</span>
            <span class="nf">puts_const</span><span class="p">(</span><span class="s">b"rust: smoltcp TxToken::consume, sending frame</span><span class="se">\n\0</span><span class="s">"</span><span class="p">);</span>
            <span class="c1">// ↓ C function</span>
            <span class="nf">e1000_tx</span><span class="p">(</span><span class="n">slice</span><span class="nf">.as_ptr</span><span class="p">(),</span> <span class="n">len</span> <span class="k">as</span> <span class="nb">c_int</span><span class="p">);</span>
        <span class="p">}</span>

        <span class="n">result</span>
    <span class="p">}</span>
<span class="p">}</span>

</code></pre></div></div>

<p>With this done, we have a working TCP/IP stack that we can use from the xv6 kernel, however the user still has no way to access these resources.</p>

<h1 id="os-syscall-layer">OS Syscall Layer</h1>

<p>To give the user access to networking resources, I chose to implement 4 syscalls:</p>

<ul>
  <li><code class="language-plaintext highlighter-rouge">int  net_listen(int port);</code>
    <ul>
      <li>Listen on TCP port <code class="language-plaintext highlighter-rouge">port</code>.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">int  net_accept(void);</code>
    <ul>
      <li>Returns 1 if a connection is established, 0 if not yet, -1 on error.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">int  net_recv(void *buf, int n);</code>
    <ul>
      <li>Returns bytes read, 0 if no data, -1 on error.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">int net_send(void *buf, int n);</code>
    <ul>
      <li>Returns bytes sent, 0 if would-block, -1 on error.</li>
    </ul>
  </li>
  <li><code class="language-plaintext highlighter-rouge">int net_close(void);</code>
    <ul>
      <li>Close current connection.</li>
    </ul>
  </li>
</ul>

<h2 id="c-side">C Side</h2>

<p>On the C side, these functions simply do argument parsing and pass the control to the Rust module:</p>

<pre><code class="language-C">int
sys_net_listen(void)
{
  int port;
  if(argint(0, &amp;port) &lt; 0)
    return -1;
  if(port &lt; 0 || port &gt; 65535)
    return -1;
  return rust_net_listen(port);
}

// int net_accept(void);
// returns 1 if a connection is established, 0 if not yet, -1 on error
int
sys_net_accept(void)
{
  return rust_net_accept();
}

// int net_recv(void *buf, int len);
int
sys_net_recv(void)
{
  int len;
  char *buf;

  if(argptr(0, &amp;buf, 0) &lt; 0) // size checked below
    return -1;
  if(argint(1, &amp;len) &lt; 0)
    return -1;
  if(len &lt; 0)
    return -1;

  return rust_net_recv(buf, len);
}

// int net_send(void *buf, int len);
int
sys_net_send(void)
{
  int len;
  char *buf;

  if(argptr(0, &amp;buf, 0) &lt; 0)
    return -1;
  if(argint(1, &amp;len) &lt; 0)
    return -1;
  if(len &lt; 0)
    return -1;

  return rust_net_send(buf, len);
}

// int net_close(void);
int
sys_net_close(void)
{
  rust_net_close();
  return 0;
}
</code></pre>

<h2 id="rust-side">Rust Side</h2>

<p>The real logic is all implement in the safe Rust module. However, due to <code class="language-plaintext highlighter-rouge">smoltcp</code>, these syscall handlers are very light:</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nd">#[no_mangle]</span>
<span class="k">pub</span> <span class="k">extern</span> <span class="s">"C"</span> <span class="k">fn</span> <span class="nf">rust_net_listen</span><span class="p">(</span><span class="n">port</span><span class="p">:</span> <span class="nb">i32</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="nb">i32</span> <span class="p">{</span>
    <span class="k">unsafe</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">sockets</span> <span class="o">=</span> <span class="k">match</span> <span class="n">SOCKET_SET</span><span class="nf">.as_mut</span><span class="p">()</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">s</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">s</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">handle</span> <span class="o">=</span> <span class="k">match</span> <span class="n">TCP_HANDLE</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">h</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">h</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">socket</span> <span class="o">=</span> <span class="n">sockets</span><span class="py">.get_mut</span><span class="p">::</span><span class="o">&lt;</span><span class="nn">tcp</span><span class="p">::</span><span class="n">Socket</span><span class="o">&gt;</span><span class="p">(</span><span class="n">handle</span><span class="p">);</span>
        <span class="k">match</span> <span class="n">socket</span><span class="nf">.listen</span><span class="p">(</span><span class="n">port</span> <span class="k">as</span> <span class="nb">u16</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(())</span> <span class="k">=&gt;</span> <span class="mi">0</span><span class="p">,</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">_</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">}</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="nd">#[no_mangle]</span>
<span class="k">pub</span> <span class="k">extern</span> <span class="s">"C"</span> <span class="k">fn</span> <span class="nf">rust_net_accept</span><span class="p">()</span> <span class="k">-&gt;</span> <span class="nb">i32</span> <span class="p">{</span>
    <span class="k">unsafe</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">sockets</span> <span class="o">=</span> <span class="k">match</span> <span class="n">SOCKET_SET</span><span class="nf">.as_mut</span><span class="p">()</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">s</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">s</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">handle</span> <span class="o">=</span> <span class="k">match</span> <span class="n">TCP_HANDLE</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">h</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">h</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">socket</span> <span class="o">=</span> <span class="n">sockets</span><span class="py">.get_mut</span><span class="p">::</span><span class="o">&lt;</span><span class="nn">tcp</span><span class="p">::</span><span class="n">Socket</span><span class="o">&gt;</span><span class="p">(</span><span class="n">handle</span><span class="p">);</span>
        <span class="k">use</span> <span class="nn">smoltcp</span><span class="p">::</span><span class="nn">socket</span><span class="p">::</span><span class="nn">tcp</span><span class="p">::</span><span class="n">State</span><span class="p">;</span>
        <span class="k">match</span> <span class="n">socket</span><span class="nf">.state</span><span class="p">()</span> <span class="p">{</span>
            <span class="nn">State</span><span class="p">::</span><span class="n">Established</span> <span class="k">=&gt;</span> <span class="mi">1</span><span class="p">,</span>
            <span class="nn">State</span><span class="p">::</span><span class="n">Listen</span> <span class="p">|</span> <span class="nn">State</span><span class="p">::</span><span class="n">SynReceived</span> <span class="p">|</span> <span class="nn">State</span><span class="p">::</span><span class="n">SynSent</span> <span class="k">=&gt;</span> <span class="mi">0</span><span class="p">,</span>
            <span class="n">_</span> <span class="k">=&gt;</span> <span class="mi">0</span><span class="p">,</span>
        <span class="p">}</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="nd">#[no_mangle]</span>
<span class="k">pub</span> <span class="k">extern</span> <span class="s">"C"</span> <span class="k">fn</span> <span class="nf">rust_net_recv</span><span class="p">(</span><span class="n">buf</span><span class="p">:</span> <span class="o">*</span><span class="k">mut</span> <span class="nb">u8</span><span class="p">,</span> <span class="n">len</span><span class="p">:</span> <span class="nb">i32</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="nb">i32</span> <span class="p">{</span>
    <span class="k">if</span> <span class="n">buf</span><span class="nf">.is_null</span><span class="p">()</span> <span class="p">||</span> <span class="n">len</span> <span class="o">&lt;=</span> <span class="mi">0</span> <span class="p">{</span>
        <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">;</span>
    <span class="p">}</span>
    <span class="k">unsafe</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">sockets</span> <span class="o">=</span> <span class="k">match</span> <span class="n">SOCKET_SET</span><span class="nf">.as_mut</span><span class="p">()</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">s</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">s</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">handle</span> <span class="o">=</span> <span class="k">match</span> <span class="n">TCP_HANDLE</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">h</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">h</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">socket</span> <span class="o">=</span> <span class="n">sockets</span><span class="py">.get_mut</span><span class="p">::</span><span class="o">&lt;</span><span class="nn">tcp</span><span class="p">::</span><span class="n">Socket</span><span class="o">&gt;</span><span class="p">(</span><span class="n">handle</span><span class="p">);</span>

        <span class="k">if</span> <span class="o">!</span><span class="n">socket</span><span class="nf">.may_recv</span><span class="p">()</span> <span class="p">{</span>
            <span class="k">return</span> <span class="mi">0</span><span class="p">;</span>
        <span class="p">}</span>

        <span class="k">let</span> <span class="n">max_len</span> <span class="o">=</span> <span class="n">len</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">;</span>
        <span class="k">let</span> <span class="k">mut</span> <span class="n">out_n</span><span class="p">:</span> <span class="nb">i32</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span>

        <span class="k">let</span> <span class="n">res</span> <span class="o">=</span> <span class="n">socket</span><span class="nf">.recv</span><span class="p">(|</span><span class="n">data</span><span class="p">|</span> <span class="p">{</span>
            <span class="k">let</span> <span class="n">n</span> <span class="o">=</span> <span class="nn">core</span><span class="p">::</span><span class="nn">cmp</span><span class="p">::</span><span class="nf">min</span><span class="p">(</span><span class="n">data</span><span class="nf">.len</span><span class="p">(),</span> <span class="n">max_len</span><span class="p">);</span>
            <span class="k">if</span> <span class="n">n</span> <span class="o">&gt;</span> <span class="mi">0</span> <span class="p">{</span>
                <span class="nn">core</span><span class="p">::</span><span class="nn">ptr</span><span class="p">::</span><span class="nf">copy_nonoverlapping</span><span class="p">(</span><span class="n">data</span><span class="nf">.as_ptr</span><span class="p">(),</span> <span class="n">buf</span><span class="p">,</span> <span class="n">n</span><span class="p">);</span>
            <span class="p">}</span>
            <span class="n">out_n</span> <span class="o">=</span> <span class="n">n</span> <span class="k">as</span> <span class="nb">i32</span><span class="p">;</span>
            <span class="c1">// consume n bytes, return n as the closure result</span>
            <span class="p">(</span><span class="n">n</span><span class="p">,</span> <span class="p">())</span>
        <span class="p">});</span>

        <span class="k">if</span> <span class="n">res</span><span class="nf">.is_err</span><span class="p">()</span> <span class="p">{</span>
            <span class="o">-</span><span class="mi">1</span>
        <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
            <span class="n">out_n</span>
        <span class="p">}</span>
    <span class="p">}</span>
<span class="p">}</span>

<span class="nd">#[no_mangle]</span>
<span class="k">pub</span> <span class="k">extern</span> <span class="s">"C"</span> <span class="k">fn</span> <span class="nf">rust_net_send</span><span class="p">(</span><span class="n">buf</span><span class="p">:</span> <span class="o">*</span><span class="k">const</span> <span class="nb">u8</span><span class="p">,</span> <span class="n">len</span><span class="p">:</span> <span class="nb">i32</span><span class="p">)</span> <span class="k">-&gt;</span> <span class="nb">i32</span> <span class="p">{</span>
    <span class="k">if</span> <span class="n">buf</span><span class="nf">.is_null</span><span class="p">()</span> <span class="p">||</span> <span class="n">len</span> <span class="o">&lt;=</span> <span class="mi">0</span> <span class="p">{</span>
        <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">;</span>
    <span class="p">}</span>
    <span class="k">unsafe</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">sockets</span> <span class="o">=</span> <span class="k">match</span> <span class="n">SOCKET_SET</span><span class="nf">.as_mut</span><span class="p">()</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">s</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">s</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">handle</span> <span class="o">=</span> <span class="k">match</span> <span class="n">TCP_HANDLE</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">h</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">h</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">socket</span> <span class="o">=</span> <span class="n">sockets</span><span class="py">.get_mut</span><span class="p">::</span><span class="o">&lt;</span><span class="nn">tcp</span><span class="p">::</span><span class="n">Socket</span><span class="o">&gt;</span><span class="p">(</span><span class="n">handle</span><span class="p">);</span>

        <span class="c1">// Only send if TCP state/window allows</span>
        <span class="k">if</span> <span class="o">!</span><span class="n">socket</span><span class="nf">.may_send</span><span class="p">()</span> <span class="p">{</span>
            <span class="k">return</span> <span class="mi">0</span><span class="p">;</span> <span class="c1">// would block / not ready</span>
        <span class="p">}</span>

        <span class="k">let</span> <span class="n">slice</span> <span class="o">=</span> <span class="nn">core</span><span class="p">::</span><span class="nn">slice</span><span class="p">::</span><span class="nf">from_raw_parts</span><span class="p">(</span><span class="n">buf</span><span class="p">,</span> <span class="n">len</span> <span class="k">as</span> <span class="nb">usize</span><span class="p">);</span>

        <span class="k">match</span> <span class="n">socket</span><span class="nf">.send_slice</span><span class="p">(</span><span class="n">slice</span><span class="p">)</span> <span class="p">{</span>
            <span class="nf">Ok</span><span class="p">(</span><span class="n">n</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">n</span> <span class="k">as</span> <span class="nb">i32</span><span class="p">,</span> <span class="c1">// actual bytes queued</span>
            <span class="nf">Err</span><span class="p">(</span><span class="n">_</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="o">-</span><span class="mi">1</span><span class="p">,</span>
        <span class="p">}</span>
    <span class="p">}</span>
<span class="p">}</span>


<span class="nd">#[no_mangle]</span>
<span class="k">pub</span> <span class="k">extern</span> <span class="s">"C"</span> <span class="k">fn</span> <span class="nf">rust_net_close</span><span class="p">()</span> <span class="p">{</span>
    <span class="k">unsafe</span> <span class="p">{</span>
        <span class="k">let</span> <span class="n">sockets</span> <span class="o">=</span> <span class="k">match</span> <span class="n">SOCKET_SET</span><span class="nf">.as_mut</span><span class="p">()</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">s</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">s</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">handle</span> <span class="o">=</span> <span class="k">match</span> <span class="n">TCP_HANDLE</span> <span class="p">{</span>
            <span class="nf">Some</span><span class="p">(</span><span class="n">h</span><span class="p">)</span> <span class="k">=&gt;</span> <span class="n">h</span><span class="p">,</span>
            <span class="nb">None</span> <span class="k">=&gt;</span> <span class="k">return</span><span class="p">,</span>
        <span class="p">};</span>
        <span class="k">let</span> <span class="n">socket</span> <span class="o">=</span> <span class="n">sockets</span><span class="py">.get_mut</span><span class="p">::</span><span class="o">&lt;</span><span class="nn">tcp</span><span class="p">::</span><span class="n">Socket</span><span class="o">&gt;</span><span class="p">(</span><span class="n">handle</span><span class="p">);</span>
        <span class="n">socket</span><span class="nf">.close</span><span class="p">();</span>
    <span class="p">}</span>
<span class="p">}</span>
</code></pre></div></div>

<h1 id="testing--conclusion">Testing &amp; Conclusion</h1>

<p>From my linux host, I’ve then created a tap device:</p>

<div class="language-bash highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="nb">sudo </span>modprobe tun
<span class="nb">sudo </span>ip tuntap add dev tap0 mode tap user <span class="s2">"</span><span class="nv">$USER</span><span class="s2">"</span>
<span class="nb">sudo </span>ip addr add 10.0.3.1/24 dev tap0
</code></pre></div></div>

<p>And put in on the <code class="language-plaintext highlighter-rouge">10.0.3.1/24</code> network. On the xv6 device I’ve then hardcoded an ip and MAC address (I don’t have a dhcp server running on my host):</p>

<div class="language-rust highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="k">const</span> <span class="n">MY_MAC_BYTES</span><span class="p">:</span> <span class="p">[</span><span class="nb">u8</span><span class="p">;</span> <span class="mi">6</span><span class="p">]</span> <span class="o">=</span> <span class="p">[</span><span class="mi">0x02</span><span class="p">,</span> <span class="mi">0xaa</span><span class="p">,</span> <span class="mi">0xbb</span><span class="p">,</span> <span class="mi">0xcc</span><span class="p">,</span> <span class="mi">0xdd</span><span class="p">,</span> <span class="mi">0xee</span><span class="p">];</span>
<span class="k">const</span> <span class="n">MY_IP_V4</span><span class="p">:</span> <span class="n">Ipv4Address</span> <span class="o">=</span> <span class="nn">Ipv4Address</span><span class="p">::</span><span class="nf">new</span><span class="p">(</span><span class="mi">10</span><span class="p">,</span> <span class="mi">0</span><span class="p">,</span> <span class="mi">3</span><span class="p">,</span> <span class="mi">2</span><span class="p">);</span>
</code></pre></div></div>

<p>And asked ChatGPT to write a simple HTTP server using the syscalls written above:</p>

<div class="language-c highlighter-rouge"><div class="highlight"><pre class="highlight"><code><span class="c1">//server.c, generated by ChatGPT 5.1</span>
<span class="cp">#include</span> <span class="cpf">"types.h"</span><span class="cp">
#include</span> <span class="cpf">"stat.h"</span><span class="cp">
#include</span> <span class="cpf">"user.h"</span><span class="cp">
</span>
<span class="c1">// Returns 1 if request body == "close"</span>
<span class="k">static</span> <span class="kt">int</span>
<span class="nf">body_is_close</span><span class="p">(</span><span class="kt">char</span> <span class="o">*</span><span class="n">buf</span><span class="p">,</span> <span class="kt">int</span> <span class="n">n</span><span class="p">)</span>
<span class="p">{</span>
  <span class="k">if</span><span class="p">(</span><span class="n">n</span> <span class="o">&lt;=</span> <span class="mi">0</span><span class="p">)</span> <span class="k">return</span> <span class="mi">0</span><span class="p">;</span>

  <span class="c1">// find "\r\n\r\n" manually</span>
  <span class="kt">int</span> <span class="n">i</span><span class="p">;</span>
  <span class="k">for</span><span class="p">(</span><span class="n">i</span> <span class="o">=</span> <span class="mi">0</span><span class="p">;</span> <span class="n">i</span><span class="o">+</span><span class="mi">3</span> <span class="o">&lt;</span> <span class="n">n</span><span class="p">;</span> <span class="n">i</span><span class="o">++</span><span class="p">){</span>
    <span class="k">if</span><span class="p">(</span><span class="n">buf</span><span class="p">[</span><span class="n">i</span><span class="p">]</span>   <span class="o">==</span> <span class="sc">'\r'</span> <span class="o">&amp;&amp;</span>
       <span class="n">buf</span><span class="p">[</span><span class="n">i</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'\n'</span> <span class="o">&amp;&amp;</span>
       <span class="n">buf</span><span class="p">[</span><span class="n">i</span><span class="o">+</span><span class="mi">2</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'\r'</span> <span class="o">&amp;&amp;</span>
       <span class="n">buf</span><span class="p">[</span><span class="n">i</span><span class="o">+</span><span class="mi">3</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'\n'</span><span class="p">)</span>
    <span class="p">{</span>
      <span class="c1">// body begins after the blank line</span>
      <span class="kt">int</span> <span class="n">body_start</span> <span class="o">=</span> <span class="n">i</span> <span class="o">+</span> <span class="mi">4</span><span class="p">;</span>

      <span class="c1">// skip spaces/newlines</span>
      <span class="k">while</span><span class="p">(</span><span class="n">body_start</span> <span class="o">&lt;</span> <span class="n">n</span> <span class="o">&amp;&amp;</span>
           <span class="p">(</span><span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="p">]</span> <span class="o">==</span> <span class="sc">' '</span> <span class="o">||</span>
            <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'\n'</span> <span class="o">||</span>
            <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'\r'</span><span class="p">))</span>
        <span class="n">body_start</span><span class="o">++</span><span class="p">;</span>

      <span class="c1">// check for "close"</span>
      <span class="k">if</span><span class="p">(</span><span class="n">body_start</span> <span class="o">+</span> <span class="mi">5</span> <span class="o">&lt;=</span> <span class="n">n</span> <span class="o">&amp;&amp;</span>
         <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="p">]</span>   <span class="o">==</span> <span class="sc">'c'</span> <span class="o">&amp;&amp;</span>
         <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="o">+</span><span class="mi">1</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'l'</span> <span class="o">&amp;&amp;</span>
         <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="o">+</span><span class="mi">2</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'o'</span> <span class="o">&amp;&amp;</span>
         <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="o">+</span><span class="mi">3</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'s'</span> <span class="o">&amp;&amp;</span>
         <span class="n">buf</span><span class="p">[</span><span class="n">body_start</span><span class="o">+</span><span class="mi">4</span><span class="p">]</span> <span class="o">==</span> <span class="sc">'e'</span><span class="p">)</span>
        <span class="k">return</span> <span class="mi">1</span><span class="p">;</span>

      <span class="k">return</span> <span class="mi">0</span><span class="p">;</span> <span class="c1">// found body, but not "close"</span>
    <span class="p">}</span>
  <span class="p">}</span>
  <span class="k">return</span> <span class="mi">0</span><span class="p">;</span> <span class="c1">// didn't find end of headers</span>
<span class="p">}</span>

<span class="kt">int</span>
<span class="nf">main</span><span class="p">(</span><span class="kt">void</span><span class="p">)</span>
<span class="p">{</span>
  <span class="k">for</span><span class="p">(;;){</span>
    <span class="c1">// Put the TCP socket back into LISTEN state each iteration.</span>
    <span class="c1">// On first iteration the socket is Closed; later it is Closed again</span>
    <span class="c1">// after net_close().</span>
    <span class="k">if</span><span class="p">(</span><span class="n">net_listen</span><span class="p">(</span><span class="mi">80</span><span class="p">)</span> <span class="o">&lt;</span> <span class="mi">0</span><span class="p">){</span>
      <span class="n">printf</span><span class="p">(</span><span class="mi">2</span><span class="p">,</span> <span class="s">"httpd: net_listen(80) failed</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>
      <span class="n">exit</span><span class="p">();</span>
    <span class="p">}</span>

    <span class="n">printf</span><span class="p">(</span><span class="mi">1</span><span class="p">,</span> <span class="s">"httpd: listening on port 80</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>

    <span class="c1">// Wait until the TCP connection reaches Established</span>
    <span class="k">while</span><span class="p">(</span><span class="n">net_accept</span><span class="p">()</span> <span class="o">==</span> <span class="mi">0</span><span class="p">)</span>
      <span class="n">sleep</span><span class="p">(</span><span class="mi">10</span><span class="p">);</span>

    <span class="n">printf</span><span class="p">(</span><span class="mi">1</span><span class="p">,</span> <span class="s">"httpd: connection established</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>

    <span class="kt">char</span> <span class="n">buf</span><span class="p">[</span><span class="mi">512</span><span class="p">];</span>
    <span class="kt">int</span> <span class="n">n</span> <span class="o">=</span> <span class="n">net_recv</span><span class="p">(</span><span class="n">buf</span><span class="p">,</span> <span class="k">sizeof</span><span class="p">(</span><span class="n">buf</span><span class="p">));</span>

    <span class="k">if</span><span class="p">(</span><span class="n">n</span> <span class="o">&gt;</span> <span class="mi">0</span><span class="p">)</span>
      <span class="n">printf</span><span class="p">(</span><span class="mi">1</span><span class="p">,</span> <span class="s">"httpd: received %d bytes</span><span class="se">\n</span><span class="s">"</span><span class="p">,</span> <span class="n">n</span><span class="p">);</span>

    <span class="k">if</span><span class="p">(</span><span class="n">body_is_close</span><span class="p">(</span><span class="n">buf</span><span class="p">,</span> <span class="n">n</span><span class="p">)){</span>
      <span class="c1">// Shutdown reply</span>
      <span class="k">static</span> <span class="k">const</span> <span class="kt">char</span> <span class="n">hdr</span><span class="p">[]</span> <span class="o">=</span>
        <span class="s">"HTTP/1.0 200 OK</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"Content-Length: 13</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"Content-Type: text/plain</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"</span><span class="se">\r\n</span><span class="s">"</span><span class="p">;</span>
      <span class="k">static</span> <span class="k">const</span> <span class="kt">char</span> <span class="n">body</span><span class="p">[]</span> <span class="o">=</span> <span class="s">"shutting down</span><span class="se">\n</span><span class="s">"</span><span class="p">;</span> <span class="c1">// 13 bytes</span>

      <span class="n">net_send</span><span class="p">((</span><span class="kt">void</span><span class="o">*</span><span class="p">)</span><span class="n">hdr</span><span class="p">,</span>  <span class="k">sizeof</span><span class="p">(</span><span class="n">hdr</span><span class="p">)</span>  <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
      <span class="n">net_send</span><span class="p">((</span><span class="kt">void</span><span class="o">*</span><span class="p">)</span><span class="n">body</span><span class="p">,</span> <span class="k">sizeof</span><span class="p">(</span><span class="n">body</span><span class="p">)</span> <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
      <span class="n">net_close</span><span class="p">();</span>

      <span class="n">printf</span><span class="p">(</span><span class="mi">1</span><span class="p">,</span> <span class="s">"httpd: close command received, exiting.</span><span class="se">\n</span><span class="s">"</span><span class="p">);</span>
      <span class="n">exit</span><span class="p">();</span>
    <span class="p">}</span> <span class="k">else</span> <span class="p">{</span>
      <span class="c1">// Normal reply</span>
      <span class="k">static</span> <span class="k">const</span> <span class="kt">char</span> <span class="n">hdr</span><span class="p">[]</span> <span class="o">=</span>
        <span class="s">"HTTP/1.0 200 OK</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"Content-Length: 13</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"Content-Type: text/plain</span><span class="se">\r\n</span><span class="s">"</span>
        <span class="s">"</span><span class="se">\r\n</span><span class="s">"</span><span class="p">;</span>
      <span class="k">static</span> <span class="k">const</span> <span class="kt">char</span> <span class="n">body</span><span class="p">[]</span> <span class="o">=</span> <span class="s">"hi from user</span><span class="se">\n</span><span class="s">"</span><span class="p">;</span> <span class="c1">// 13 bytes</span>

      <span class="n">net_send</span><span class="p">((</span><span class="kt">void</span><span class="o">*</span><span class="p">)</span><span class="n">hdr</span><span class="p">,</span>  <span class="k">sizeof</span><span class="p">(</span><span class="n">hdr</span><span class="p">)</span>  <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
      <span class="n">net_send</span><span class="p">((</span><span class="kt">void</span><span class="o">*</span><span class="p">)</span><span class="n">body</span><span class="p">,</span> <span class="k">sizeof</span><span class="p">(</span><span class="n">body</span><span class="p">)</span> <span class="o">-</span> <span class="mi">1</span><span class="p">);</span>
      <span class="n">net_close</span><span class="p">();</span>

    <span class="p">}</span>
  <span class="p">}</span>
<span class="p">}</span>
</code></pre></div></div>

<p>This server returns a simple message when a GET request is sent, and shuts down when someones POSTs “close”.</p>

<p><img src="/assets/posts/xv6-networking/final_test.png" alt="final test" /></p>
<blockquote>
  <p><em>On the left: qemu running xv6 with rust networking, on the right: linux host connecting to the server. The final <code class="language-plaintext highlighter-rouge">ls</code> output shows that sending a <code class="language-plaintext highlighter-rouge">close</code> in the post payload shuts down the server.</em></p>
</blockquote>

<h1 id="code--patch">Code &amp; Patch</h1>

<p>The code is accessible at <a href="https://github.com/Ferryistaken/xv6-public">github.com/Ferryistaken/xv6-public</a>, and a full patch is pasted below.</p>

<p><a href="/assets/posts/xv6-networking/patch.diff">⤓ patch.diff</a></p>

<h3 id="thanks--acknowledgements">Thanks &amp; Acknowledgements</h3>

<p>Special thanks to my <em>CS3210: Design of Operating Systems</em> professor <a href="https://mikespecter.com/">Michael Specter</a>, <a href="https://xiayingp.gitbook.io/build_a_os">this</a> OS guide, and the <a href="https://github.com/smoltcp-rs/smoltcp">smoltcp</a> dev team.</p>

    </div>
