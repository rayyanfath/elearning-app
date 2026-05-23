// Helper function for login/register toggle
function showForm(formType) {
    const loginForm = document.getElementById('form-login');
    const registerForm = document.getElementById('form-register');
    const btnLogin = document.getElementById('btn-login');
    const btnRegister = document.getElementById('btn-register');

    if (formType === 'login') {
        loginForm.style.display = 'block';
        registerForm.style.display = 'none';
        btnLogin.classList.add('active');
        btnRegister.classList.remove('active');
    } else {
        loginForm.style.display = 'none';
        registerForm.style.display = 'block';
        btnRegister.classList.add('active');
        btnLogin.classList.remove('active');
    }
}

// Add simple micro-animations for stickers in TK Area
document.addEventListener('DOMContentLoaded', () => {
    const stickers = document.querySelectorAll('.sticker');
    stickers.forEach(sticker => {
        sticker.addEventListener('click', () => {
            sticker.style.transform = 'scale(1.5) rotate(15deg)';
            setTimeout(() => {
                sticker.style.transform = 'scale(1) rotate(0deg)';
            }, 300);
        });
    });
});
