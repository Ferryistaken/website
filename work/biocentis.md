---
layout: work_detail
title: Biocentis
location: Milan, Italy
role: Software Engineer - Bioinformatics
duration: May 2023 - August 2023
logo: /assets/img/work_experiences/biocentis.png
---

At Biocentis, an **agrotech** firm specializing in **vector pest control** through **genetic engineering**, I worked on a **GPU Agent-Based Model** which simulated everything from the genotype to the swarm flight patterns of the _Drosophila Suzukii_.

During my time, I brought the Agent Based Simulator's execution time **from 8 hours** in the Python simulator **to just over 3 minutes** with the C++ algorithm.

I did this in many ways:
- The biggest change was going from a Python program that ran on the CPU to a C++ Real-Time GPU-native program (FLAMEGPU RTC).
- Implementing **chunking** in data transfer from the GPU's memory to the system's memory also brought simulation time down, because data transfer and simulation could happen at the same time.
- Developing a resource-saving data structure to store simulation state information to minimize the amount of data transfered (and saved) between CPU and GPU.
- Employing pre-processing strategies to minimize the amount of trigonometric calculations done during simulation times.

I also worked on a web-based visualizer for the simulation data in plotly (which for testing purposes was centered on Rome, my hometown), shown below:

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

