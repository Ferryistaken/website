---
layout: post
title: "How to Quality Control RNA from ArchR objects"
date: 2023-09-25T08:20:17Z
tags: [bioinformatics, single-cell, scRNA, scATAC, archr, seurat, genomics]
description: Guide on how to do RNA quality control an ArchR object.
toc: true
words: 590
raw: true
---
<ul><li><a href="#introduction">Introduction</a></li><li><a href="#loading-the-data">Loading the data</a><ul><li><a href="#quality-control">Quality Control</a></li><li><a href="#atac-quality-control">ATAC Quality Control</a></li><li><a href="#rna-quality-control">RNA Quality Control</a></li></ul></li><li><a href="#conclusions">Conclusions</a></li></ul>
<h1 id="introduction">Introduction</h1>
<p>When doing single cell multiome analysis (ATAC + RNA) in R using packages like <a href="https://satijalab.org/seurat/">Seurat</a> or <a href="https://www.archrproject.com/">ArchR</a>, it is useful to load both the scRNA-seq and scATAC-seq datasets in the same object under the same framework.</p>
<p>This however brings some problems, as ArchR doesn’t have built-in functions or tutorials on how to filter out bad RNA reads from the ArchR object, and vice versa from the Seurat object.</p>
<p>This is an easy problem to fix, however I haven’t found any easy resources online that explain the very simple process, and chose to write my own.</p>
<h1 id="loading-the-data">Loading the data</h1>
<p>For this tutorial, I’m going to use ArchR as the main framework. I first load in the data like this:</p>
<pre><code>inputFiles &lt;- &quot;data/&lt;your-file-name&gt;&quot;

ArrowFiles &lt;- createArrowFiles(
  inputFiles = inputFiles,
  minTSS = 0,
  minFrags = 500, 
  addTileMat = TRUE,
  addGeneScoreMat = TRUE
)

proj &lt;- ArchRProject(ArrowFiles)

seRNA &lt;- import10xFeatureMatrix(
  input = c(&quot;data/pbmc_unsorted_10k_filtered_feature_bc_matrix.h5&quot;),
  names = c(&quot;PBMC_10k&quot;)
)

proj &lt;- addGeneExpressionMatrix(input = proj, seRNA = seRNA, force = TRUE)

# Filter out NA Reads
proj &lt;- proj[!is.na(proj$Gex_nGenes) &amp; 
               !is.na(proj$Gex_MitoRatio)]
</code></pre>
<h2 id="quality-control">Quality Control</h2>
<p>Then, I start my quality control pipeline. In this case, I want to set the <em>minTSS</em> to 12, <em>minFrags</em> to 1200, <em>minFeatures</em> to 600, <em>maxFeatures</em> to 4000 and <em>maxMT</em> to 0.019.</p>
<pre><code>minTSS &lt;- 12
minFrags &lt;- 1200

minFeatures &lt;- 600
maxFeatures &lt;- 4000
maxMT &lt;- 0.019
</code></pre>
<h2 id="atac-quality-control">ATAC Quality Control</h2>
<p>In order to filter out ATAC cells that don’t pass these thresholds, I can index into the ArchR object like so:</p>
<pre><code>proj &lt;- proj[proj$TSSEnrichment &gt; minTSS &amp; proj$nFrags &gt; minFrags]
</code></pre>
<h2 id="rna-quality-control">RNA Quality Control</h2>
<p>I can then repeat the same process for the RNA data.</p>
<pre><code>proj &lt;- proj[proj$Gex_nGenes &gt; minFeatures
             &amp; proj$Gex_nGenes &lt; maxFeatures
             &amp; proj$Gex_MitoRatio &lt; maxMT]
</code></pre>
<h1 id="conclusions">Conclusions</h1>
<p>This might be obvious for a lot of people, and it is after getting some experience with bioinformatics. I just wanted to make this short post to make the knowledge more accessible, as I don’t think that anyone should lose 30 minutes trying to figure this out, like I did.</p>
