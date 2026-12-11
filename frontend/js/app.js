const API_URL = "/api";

let statesData = [];
let selectedState = null;

async function fetchAPI(endpoint) {
    const response = await fetch(`${API_URL}${endpoint}`);

    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }

    return response.json();
}

// NATIONAL METRICS
async function loadOverview() {
    const data = await fetchAPI("/overview");

    document.getElementById("total-jobs").textContent =
        data.total_jobs.toLocaleString();

    document.getElementById("states-covered").textContent =
        data.states_covered;

    document.getElementById("top-skill").textContent =
        data.top_skill;

    document.getElementById("top-percentage").textContent =
        `${data.top_skill_percentage}%`;
}

// TOP SKILLS
async function loadSkills() {
    const skills = await fetchAPI("/skills?limit=10");

    const container = document.getElementById("skills-list");

    const maxCount = Math.max(...skills.map(skill => skill.job_count));

    container.innerHTML = skills.map(skill => `
        <div class="skill-row">
            <span>${skill.skill}</span>
            <div class="skill-bar">
                <div class="skill-bar-fill"
                     style="width:${(skill.job_count / maxCount) * 100}%">
                </div>
            </div>
            <span class="skill-value">${skill.job_count}</span>
        </div>
    `).join("");
}

// STATE DETAILS
async function showState(name) {
    try {
        const data = await fetchAPI(
            `/states/${encodeURIComponent(name)}`
        );

        selectedState = name;

        document.getElementById("selected-state").textContent =
            data.state.toUpperCase();

        const container = document.getElementById("state-content");

        container.innerHTML = `
            <div class="state-stat">
                <span>TOTAL JOB LISTINGS</span>
                <strong>${data.total_jobs}</strong>
            </div>

            <div class="state-stat">
                <span>LISTINGS WITH MATCHING SKILLS</span>
                <strong>${data.matching_jobs}</strong>
            </div>

            <div class="state-stat">
                <span>SKILL MATCH RATE</span>
                <strong>${data.matching_percentage}%</strong>
            </div>

            <div class="state-stat">
                <span>TOP REQUESTED SKILLS</span>
            </div>

            ${data.skills.slice(0, 8).map(skill => `
                <div class="skill-row">
                    <span>${skill.skill}</span>
                    <div class="skill-bar">
                        <div class="skill-bar-fill"
                             style="width:${skill.percentage}%">
                        </div>
                    </div>
                    <span class="skill-value">${skill.percentage}%</span>
                </div>
            `).join("")}
        `;

    } catch (error) {
        console.error("State detail error:", error);
    }
}

// INTERACTIVE US MAP
async function loadMap() {
    statesData = await fetchAPI("/states");

    const container = document.getElementById("map-container");
    const svg = d3.select("#us-map");

    document.getElementById("map-loading").textContent =
        "LOADING GEOGRAPHIC DATA...";

    const width = 900;
    const height = 560;

    svg.attr("viewBox", `0 0 ${width} ${height}`)
       .attr("preserveAspectRatio", "xMidYMid meet");

    const geoData = await d3.json(
        "https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json"
    );

    const features = topojson.feature(
        geoData,
        geoData.objects.states
    ).features;

    const stateNames = new Map([
        ["01", "Alabama"], ["02", "Alaska"],
        ["04", "Arizona"], ["05", "Arkansas"],
        ["06", "California"], ["08", "Colorado"],
        ["09", "Connecticut"], ["10", "Delaware"],
        ["11", "Washington, D.C."], ["12", "Florida"],
        ["13", "Georgia"], ["15", "Hawaii"],
        ["16", "Idaho"], ["17", "Illinois"],
        ["18", "Indiana"], ["19", "Iowa"],
        ["20", "Kansas"], ["21", "Kentucky"],
        ["22", "Louisiana"], ["23", "Maine"],
        ["24", "Maryland"], ["25", "Massachusetts"],
        ["26", "Michigan"], ["27", "Minnesota"],
        ["28", "Mississippi"], ["29", "Missouri"],
        ["30", "Montana"], ["31", "Nebraska"],
        ["32", "Nevada"], ["33", "New Hampshire"],
        ["34", "New Jersey"], ["35", "New Mexico"],
        ["36", "New York"], ["37", "North Carolina"],
        ["38", "North Dakota"], ["39", "Ohio"],
        ["40", "Oklahoma"], ["41", "Oregon"],
        ["42", "Pennsylvania"], ["44", "Rhode Island"],
        ["45", "South Carolina"], ["46", "South Dakota"],
        ["47", "Tennessee"], ["48", "Texas"],
        ["49", "Utah"], ["50", "Vermont"],
        ["51", "Virginia"], ["53", "Washington"],
        ["54", "West Virginia"], ["55", "Wisconsin"],
        ["56", "Wyoming"]
    ]);

    const dataByState = new Map(
        statesData.map(state => [state.state, state])
    );

    const projection = d3.geoAlbersUsa()
        .fitSize([width - 30, height - 30], {
            type: "FeatureCollection",
            features
        });

    const path = d3.geoPath(projection);

    const tooltip = d3.select(container)
        .append("div")
        .attr("class", "map-tooltip")
        .style("display", "none");

    document.getElementById("map-loading").style.display = "none";

    svg.selectAll("path")
        .data(features)
        .join("path")
        .attr("d", path)
        .attr("class", "state-shape")
        .attr("fill", "#080f08")
        .attr("stroke", "#176b16")
        .attr("stroke-width", 1)
        .on("mouseenter", function(event, feature) {
            const name = stateNames.get(
                String(feature.id).padStart(2, "0")
            );

            const state = dataByState.get(name);

            d3.select(this)
                .raise()
                .attr("fill", "#39ff14")
                .attr("stroke", "#b4ffab")
                .attr("stroke-width", 2)
                .style("filter", "drop-shadow(0 0 8px #39ff14)");

            if (state) {
                tooltip
                    .style("display", "block")
                    .html(`
                        <strong>${name}</strong><br>
                        JOBS: ${state.total_jobs}<br>
                        MATCH: ${state.matching_percentage}%
                    `);
            } else {
                tooltip
                    .style("display", "block")
                    .html(`<strong>${name || "NO DATA"}</strong>`);
            }
        })
        .on("mousemove", function(event) {
            const [x, y] = d3.pointer(event, container);

            tooltip
                .style("left", `${x + 15}px`)
                .style("top", `${y - 15}px`);
        })
        .on("mouseleave", function() {
            d3.select(this)
                .attr("fill", "#080f08")
                .attr("stroke", "#176b16")
                .attr("stroke-width", 1)
                .style("filter", "none");

            tooltip.style("display", "none");
        })
        .on("click", function(event, feature) {
            const name = stateNames.get(
                String(feature.id).padStart(2, "0")
            );

            if (name && dataByState.has(name)) {
                showState(name);
            }
        });
}

// INITIALIZE DASHBOARD
async function initializeDashboard() {
    try {
        await Promise.all([
            loadOverview(),
            loadSkills(),
            loadMap()
        ]);
    } catch (error) {
        console.error("Dashboard initialization error:", error);

        document.getElementById("map-loading").textContent =
            "ERROR LOADING DASHBOARD. CHECK API CONNECTION.";
    }
}

initializeDashboard();
