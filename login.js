document.addEventListener('DOMContentLoaded', () => {
  const roleBtns = document.querySelectorAll('.role-btn');
  const adminGroup = document.getElementById('admin-group');
  const adminCodeInput = document.getElementById('admin-code');
  const loginForm = document.getElementById('login-form');
  const loginError = document.getElementById('login-error');
  
  let currentRole = 'user';

  roleBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      
      // Update active state
      roleBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      
      // Toggle admin fields
      currentRole = btn.dataset.role;
      if (currentRole === 'admin') {
        adminGroup.classList.remove('hidden');
        adminCodeInput.setAttribute('required', 'true');
      } else {
        adminGroup.classList.add('hidden');
        adminCodeInput.removeAttribute('required');
      }
      
      // Clear error on tab switch
      loginError.classList.add('hidden');
      loginError.textContent = '';
    });
  });

  loginForm.addEventListener('submit', (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    
    loginError.classList.add('hidden');

    if (username && password) {
      if (currentRole === 'admin') {
        const adminCode = adminCodeInput.value;
        // Simple demo logic
        if (adminCode === 'admin123') {
          // Success
          sessionStorage.setItem('metropulse_role', 'admin');
          sessionStorage.setItem('metropulse_user', username);
          window.location.href = './index.html';
        } else {
          loginError.textContent = 'ACCESS DENIED: Invalid administrator passcode.';
          loginError.classList.remove('hidden');
        }
      } else {
        // User login
        sessionStorage.setItem('metropulse_role', 'user');
        sessionStorage.setItem('metropulse_user', username);
        window.location.href = './user_dashboard.html';
      }
    }
  });
});
