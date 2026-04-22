// Step Navigation Logic for Feedback Form
let currentStep = 1;
const totalSteps = 3;

function updateStepperUI() {
    for (let i = 1; i <= totalSteps; i++) {
        const stepIndicator = document.getElementById(`step-${i}-indicator`);
        if (stepIndicator) {
            if (i === currentStep) {
                stepIndicator.classList.add('active');
            } else {
                stepIndicator.classList.remove('active');
            }
        }
    }
}

function validateStep(stepIndex) {
    const stepDiv = document.getElementById(`step-${stepIndex}`);
    if (!stepDiv) return true;
    
    // Check all required inputs in the current step
    const inputs = stepDiv.querySelectorAll('input[required], textarea[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid'); // Add invalid class for CSS styling if needed
            isValid = false;
        } else {
            input.classList.remove('is-invalid');
            
            // Pattern validation for mobile
            if (input.name === 'mobile' && !input.value.match(/^[0-9]{10}$/)) {
                alert("Please enter a valid 10-digit mobile number.");
                isValid = false;
            }
        }
    });

    if (!isValid) {
        alert("Please fill out all required fields correctly before proceeding.");
    }
    return isValid;
}

function nextStep(stepIndex) {
    if (!validateStep(stepIndex)) return;
    
    // Simulate OTP sending delay
    if (stepIndex === 1) {
        const btn = event.currentTarget;
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Sending OTP...';
        btn.disabled = true;
        
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
            transitionStep(stepIndex, stepIndex + 1);
        }, 800);
    } 
    // Simulate OTP verification delay
    else if (stepIndex === 2) {
        const otpInput = document.getElementById('otp').value;
        if (otpInput !== "1234") {
            alert("Invalid OTP. Hint: Use 1234 for demo.");
            return;
        }
        
        const btn = event.currentTarget;
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Verifying...';
        btn.disabled = true;
        
        setTimeout(() => {
            btn.innerHTML = originalText;
            btn.disabled = false;
            transitionStep(stepIndex, stepIndex + 1);
        }, 800);
    } else {
        transitionStep(stepIndex, stepIndex + 1);
    }
}

function prevStep(stepIndex) {
    transitionStep(stepIndex, stepIndex - 1);
}

function transitionStep(fromStep, toStep) {
    // Hide current
    const currentStepDiv = document.getElementById(`step-${fromStep}`);
    if (currentStepDiv) {
        currentStepDiv.style.display = 'none';
        currentStepDiv.classList.remove('active');
    }
    
    // Show next
    const toStepDiv = document.getElementById(`step-${toStep}`);
    if (toStepDiv) {
        toStepDiv.style.display = 'block';
        toStepDiv.classList.add('fade-in');
        currentStep = toStep;
        updateStepperUI();
    }
}

// Fade out flash messages after 5 seconds
document.addEventListener('DOMContentLoaded', () => {
    const flashMessages = document.querySelectorAll('.alert');
    if (flashMessages.length > 0) {
        setTimeout(() => {
            flashMessages.forEach(msg => {
                msg.style.opacity = '0';
                msg.style.transition = 'opacity 0.5s ease';
                setTimeout(() => msg.remove(), 500);
            });
        }, 5000);
    }
});
