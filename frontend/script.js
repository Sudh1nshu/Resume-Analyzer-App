// ===============================
// ELEMENTS
// ===============================

const resumeFile = document.getElementById("resumeFile");
const uploadArea = document.getElementById("uploadArea");

const fileInfo = document.getElementById("fileInfo");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");

const removeFile = document.getElementById("removeFile");

const jobDescription = document.getElementById("jobDescription");
const characterCount = document.getElementById("characterCount");
const clearJD = document.getElementById("clearJD");

const analyzeBtn = document.getElementById("analyzeBtn");

const loadingSection = document.getElementById("loadingSection");
const results = document.getElementById("results");

const newAnalysis = document.getElementById("newAnalysis");


// ===============================
// CONFIGURATION
// ===============================

const API_URL = "http://127.0.0.1:8000/analyze";

const allowedTypes = [
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
];

const maxFileSize = 10 * 1024 * 1024; // 10 MB


// ===============================
// FILE UPLOAD
// ===============================

uploadArea.addEventListener("click", () => {
    resumeFile.click();
});


resumeFile.addEventListener("change", () => {

    if (resumeFile.files.length === 0) {
        return;
    }

    const file = resumeFile.files[0];

    if (!validateFile(file)) {
        resumeFile.value = "";
        return;
    }

    displayFile(file);
});


// ===============================
// VALIDATE FILE
// ===============================

function validateFile(file) {

    if (!allowedTypes.includes(file.type)) {

        alert("Please upload a PDF, DOC, or DOCX file.");

        return false;
    }

    if (file.size > maxFileSize) {

        alert("File size must be less than 10 MB.");

        return false;
    }

    return true;
}


// ===============================
// DISPLAY FILE
// ===============================

function displayFile(file) {

    fileName.textContent = file.name;

    fileSize.textContent = formatFileSize(file.size);

    fileInfo.classList.remove("hidden");

    uploadArea.classList.add("hidden");
}


// ===============================
// FORMAT FILE SIZE
// ===============================

function formatFileSize(bytes) {

    if (bytes < 1024) {
        return bytes + " B";
    }

    if (bytes < 1024 * 1024) {
        return (bytes / 1024).toFixed(1) + " KB";
    }

    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
}


// ===============================
// REMOVE FILE
// ===============================

removeFile.addEventListener("click", () => {

    resumeFile.value = "";

    fileInfo.classList.add("hidden");

    uploadArea.classList.remove("hidden");
});


// ===============================
// DRAG & DROP
// ===============================

uploadArea.addEventListener("dragover", (event) => {

    event.preventDefault();

    uploadArea.classList.add("dragover");
});


uploadArea.addEventListener("dragleave", () => {

    uploadArea.classList.remove("dragover");
});


uploadArea.addEventListener("drop", (event) => {

    event.preventDefault();

    uploadArea.classList.remove("dragover");

    const file = event.dataTransfer.files[0];

    if (!file) {
        return;
    }

    if (!validateFile(file)) {
        return;
    }

    try {

        const dataTransfer = new DataTransfer();

        dataTransfer.items.add(file);

        resumeFile.files = dataTransfer.files;

        displayFile(file);

    } catch (error) {

        console.error("Drag and drop error:", error);

        alert("Unable to upload this file. Please select it manually.");
    }
});


// ===============================
// JOB DESCRIPTION CHARACTER COUNT
// ===============================

jobDescription.addEventListener("input", () => {

    characterCount.textContent =
        `${jobDescription.value.length.toLocaleString()} characters`;
});


// ===============================
// CLEAR JOB DESCRIPTION
// ===============================

clearJD.addEventListener("click", () => {

    jobDescription.value = "";

    characterCount.textContent = "0 characters";
});


// ===============================
// ANALYZE RESUME
// ===============================

analyzeBtn.addEventListener("click", async () => {

    // -------------------------------
    // Validate resume
    // -------------------------------

    if (!resumeFile.files || resumeFile.files.length === 0) {

        alert("Please upload a resume first.");

        return;
    }


    // -------------------------------
    // Validate job description
    // -------------------------------

    if (!jobDescription.value.trim()) {

        alert("Please paste the job description.");

        return;
    }


    // -------------------------------
    // Get file
    // -------------------------------

    const file = resumeFile.files[0];


    if (!validateFile(file)) {
        return;
    }


    // -------------------------------
    // Disable button
    // -------------------------------

    analyzeBtn.disabled = true;


    // -------------------------------
    // Hide previous results
    // -------------------------------

    results.classList.add("hidden");


    // -------------------------------
    // Show loading
    // -------------------------------

    loadingSection.classList.remove("hidden");


    loadingSection.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });


    try {

        // -------------------------------
        // Create FormData
        // -------------------------------

        const formData = new FormData();

        formData.append("resume", file);

        formData.append(
            "job_description",
            jobDescription.value.trim()
        );


        // -------------------------------
        // Send request to FastAPI
        // -------------------------------

        const response = await fetch(
            API_URL,
            {
                method: "POST",
                body: formData
            }
        );


        // -------------------------------
        // Get response
        // -------------------------------

        let data;

        try {

            data = await response.json();

        } catch (jsonError) {

            throw new Error(
                `Server returned an invalid response. HTTP ${response.status}`
            );
        }


        // -------------------------------
        // Handle HTTP errors
        // -------------------------------

        if (!response.ok) {

            let errorMessage = "Analysis failed.";

            if (data && data.detail) {

                if (typeof data.detail === "string") {

                    errorMessage = data.detail;

                } else {

                    errorMessage =
                        JSON.stringify(data.detail);
                }
            }

            throw new Error(errorMessage);
        }


        // -------------------------------
        // Validate response
        // -------------------------------

        if (!data) {

            throw new Error(
                "The server returned an empty response."
            );
        }


        // -------------------------------
        // Get analysis
        // -------------------------------

        const analysis = data.analysis || data;


        if (!analysis) {

            throw new Error(
                "No analysis data was returned by the server."
            );
        }


        // -------------------------------
        // Hide loading
        // -------------------------------

        loadingSection.classList.add("hidden");


        // -------------------------------
        // Display results
        // -------------------------------

        displayResults(analysis);


    } catch (error) {

        console.error("Analysis error:", error);

        loadingSection.classList.add("hidden");

        alert(
            "Something went wrong:\n\n" +
            error.message
        );

    } finally {

        // -------------------------------
        // Re-enable button
        // -------------------------------

        analyzeBtn.disabled = false;
    }

});


// ===============================
// DISPLAY RESULTS
// ===============================

function displayResults(data) {

    if (!data) {

        alert("No analysis data available.");

        return;
    }


    // -------------------------------
    // Normalize arrays
    // -------------------------------

    const matchedSkills =
        Array.isArray(data.matchedSkills)
            ? data.matchedSkills
            : [];

    const missingSkills =
        Array.isArray(data.missingSkills)
            ? data.missingSkills
            : [];

    const strengths =
        Array.isArray(data.strengths)
            ? data.strengths
            : [];

    const concerns =
        Array.isArray(data.concerns)
            ? data.concerns
            : [];

    const questions =
        Array.isArray(data.questions)
            ? data.questions
            : [];


    // -------------------------------
    // Score
    // -------------------------------

    const scoreElement =
        document.getElementById("scoreValue");

    const scoreProgress =
        document.getElementById("scoreProgress");


    let score = Number(data.score);

    if (Number.isNaN(score)) {
        score = 0;
    }

    score = Math.max(0, Math.min(100, score));


    if (scoreElement) {
        scoreElement.textContent = score;
    }


    if (scoreProgress) {
        scoreProgress.style.width = score + "%";
    }


    // -------------------------------
    // Recommendation
    // -------------------------------

    const recommendation =
        document.getElementById("recommendation");


    if (recommendation) {

        recommendation.textContent =
            data.recommendation || "No recommendation available.";
    }


    // -------------------------------
    // Candidate Summary
    // -------------------------------

    const candidateSummary =
        document.getElementById("candidateSummary");


    if (candidateSummary) {

        candidateSummary.textContent =
            data.summary || "No summary available.";
    }


    // -------------------------------
    // Matched Skills
    // -------------------------------

    const matchedContainer =
        document.getElementById("matchedSkills");


    if (matchedContainer) {

        matchedContainer.innerHTML = "";

        matchedSkills.forEach((skill) => {

            const element =
                document.createElement("span");

            element.className = "skill matched";

            element.textContent = "✓ " + skill;

            matchedContainer.appendChild(element);
        });
    }


    // -------------------------------
    // Missing Skills
    // -------------------------------

    const missingContainer =
        document.getElementById("missingSkills");


    if (missingContainer) {

        missingContainer.innerHTML = "";

        missingSkills.forEach((skill) => {

            const element =
                document.createElement("span");

            element.className = "skill missing";

            element.textContent = "✕ " + skill;

            missingContainer.appendChild(element);
        });
    }


    // -------------------------------
    // Strengths
    // -------------------------------

    const strengthsContainer =
        document.getElementById("strengths");


    if (strengthsContainer) {

        strengthsContainer.innerHTML = "";

        strengths.forEach((strength) => {

            const li =
                document.createElement("li");

            li.textContent = strength;

            strengthsContainer.appendChild(li);
        });
    }


    // -------------------------------
    // Concerns
    // -------------------------------

    const concernsContainer =
        document.getElementById("concerns");


    if (concernsContainer) {

        concernsContainer.innerHTML = "";

        concerns.forEach((concern) => {

            const li =
                document.createElement("li");

            li.textContent = concern;

            concernsContainer.appendChild(li);
        });
    }


    // -------------------------------
    // Interview Questions
    // -------------------------------

    const questionsContainer =
        document.getElementById("questions");


    if (questionsContainer) {

        questionsContainer.innerHTML = "";

        questions.forEach((question, index) => {

            const div =
                document.createElement("div");

            div.className = "question";


            const number =
                document.createElement("span");

            number.className = "question-number";

            number.textContent = `${index + 1}.`;


            const questionText =
                document.createTextNode(` ${question}`);


            div.appendChild(number);

            div.appendChild(questionText);

            questionsContainer.appendChild(div);
        });
    }


    // -------------------------------
    // Update matched count
    // -------------------------------

    const successCount =
        document.querySelector(".success-count");


    if (successCount) {

        successCount.textContent =
            matchedSkills.length;
    }


    // -------------------------------
    // Update missing count
    // -------------------------------

    const warningCount =
        document.querySelector(".warning-count");


    if (warningCount) {

        warningCount.textContent =
            missingSkills.length;
    }


    // -------------------------------
    // Show results
    // -------------------------------

    results.classList.remove("hidden");


    // -------------------------------
    // Scroll to results
    // -------------------------------

    setTimeout(() => {

        results.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    }, 100);
}


// ===============================
// NEW ANALYSIS
// ===============================

newAnalysis.addEventListener("click", () => {

    // -------------------------------
    // Hide results
    // -------------------------------

    results.classList.add("hidden");


    // -------------------------------
    // Reset resume
    // -------------------------------

    resumeFile.value = "";

    fileInfo.classList.add("hidden");

    uploadArea.classList.remove("hidden");


    // -------------------------------
    // Reset job description
    // -------------------------------

    jobDescription.value = "";

    characterCount.textContent = "0 characters";


    // -------------------------------
    // Hide loading
    // -------------------------------

    loadingSection.classList.add("hidden");


    // -------------------------------
    // Enable analyze button
    // -------------------------------

    analyzeBtn.disabled = false;


    // -------------------------------
    // Scroll to top
    // -------------------------------

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
});