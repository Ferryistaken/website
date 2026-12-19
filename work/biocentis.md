---
layout: work_detail
title: Biocentis
location: Milan, Italy
role: Software Engineer - Bioinformatics
duration: May 2023 - August 2023
logo: /assets/img/work_experiences/biocentis.png
raw: true
---
<p>At Biocentis, an <strong>agrotech</strong> firm specializing in <strong>vector pest control</strong> through <strong>genetic engineering</strong>, I worked on a <strong>GPU Agent-Based Model</strong> which simulated everything from the genotype to the swarm flight patterns of the <em>Drosophila Suzukii</em>.</p>
<p>During my time, I brought the Agent Based Simulator’s execution time <strong>from 8 hours</strong> in the Python simulator <strong>to just over 3 minutes</strong> with the C++ algorithm.</p>
<p>I did this in many ways:</p>
<ul>
<li>The biggest change was going from a Python program that ran on the CPU to a C++ Real-Time GPU-native program (FLAMEGPU RTC).</li>
<li>Implementing <strong>chunking</strong> in data transfer from the GPU’s memory to the system’s memory also brought simulation time down, because data transfer and simulation could happen at the same time.</li>
<li>Developing a resource-saving data structure to store simulation state information to minimize the amount of data transfered (and saved) between CPU and GPU.</li>
<li>Employing pre-processing strategies to minimize the amount of trigonometric calculations done during simulation times.</li>
</ul>
<p>I also worked on a web-based visualizer for the simulation data in plotly (which for testing purposes was centered on Rome, my hometown), shown below:</p>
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
<div class="image-item"><a href="/assets/img/work_experiences/biocentis-images/1biocentis-sim.png" title="1biocentis-sim"><img src="/assets/img/work_experiences/biocentis-images/1biocentis-sim.png" alt="1biocentis-sim" title="1biocentis-sim" /></a></div>
<div class="image-item"><a href="/assets/img/work_experiences/biocentis-images/biocentis-output.png" title="biocentis-output"><img src="/assets/img/work_experiences/biocentis-images/biocentis-output.png" alt="biocentis-output" title="biocentis-output" /></a></div>
</div>
