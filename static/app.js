// Global variables
let currentUser = null;
let authToken = localStorage.getItem('authToken');

// API base URL
const API_BASE = 'http://localhost:5000/api';

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Check if user is already logged in
    if (authToken) {
        checkAuthStatus();
    } else {
        showLoginScreen();
    }

    // Set up event listeners
    setupEventListeners();
}

function setupEventListeners() {
    // Login form
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', handleLogin);
    }

    // Logout button
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', handleLogout);
    }

    // Navigation
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', function() {
            const section = this.getAttribute('data-section');
            showSection(section);
        });
    });

    // New renovation button
    const newRenovationBtn = document.getElementById('newRenovationBtn');
    if (newRenovationBtn) {
        newRenovationBtn.addEventListener('click', showNewRenovationModal);
    }
}

// Authentication functions
async function handleLogin(event) {
    event.preventDefault();
    
    const email = document.getElementById('email').value;
    const password = document.getElementById('password').value;
    const errorDiv = document.getElementById('loginError');

    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (response.ok) {
            authToken = data.access_token;
            currentUser = data.user;
            localStorage.setItem('authToken', authToken);
            localStorage.setItem('user', JSON.stringify(currentUser));
            showMainApp();
            loadDashboard();
        } else {
            errorDiv.textContent = data.error || 'Login failed';
            errorDiv.classList.remove('d-none');
        }
    } catch (error) {
        console.error('Login error:', error);
        errorDiv.textContent = 'Network error. Please try again.';
        errorDiv.classList.remove('d-none');
    }
}

async function checkAuthStatus() {
    try {
        const response = await fetch(`${API_BASE}/auth/profile`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            currentUser = await response.json();
            localStorage.setItem('user', JSON.stringify(currentUser));
            showMainApp();
            loadDashboard();
        } else {
            localStorage.removeItem('authToken');
            localStorage.removeItem('user');
            showLoginScreen();
        }
    } catch (error) {
        console.error('Auth check error:', error);
        localStorage.removeItem('authToken');
        localStorage.removeItem('user');
        showLoginScreen();
    }
}

function handleLogout() {
    localStorage.removeItem('authToken');
    localStorage.removeItem('user');
    authToken = null;
    currentUser = null;
    showLoginScreen();
}

// UI functions
function showLoginScreen() {
    document.getElementById('loginScreen').classList.remove('d-none');
    document.getElementById('mainApp').classList.add('d-none');
}

function showMainApp() {
    document.getElementById('loginScreen').classList.add('d-none');
    document.getElementById('mainApp').classList.remove('d-none');
    
    // Update user info
    if (currentUser) {
        document.getElementById('userInfo').textContent = `${currentUser.first_name} ${currentUser.last_name} (${currentUser.role})`;
        
        // Show admin navigation if user is admin
        if (currentUser.role === 'admin') {
            document.getElementById('adminNav').classList.remove('d-none');
        }
    }
}

function showSection(sectionName) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(section => {
        section.classList.remove('active');
    });
    
    // Remove active class from all nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Show selected section
    const targetSection = document.getElementById(`${sectionName}Section`);
    if (targetSection) {
        targetSection.classList.add('active');
    }
    
    // Add active class to nav item
    const navItem = document.querySelector(`[data-section="${sectionName}"]`);
    if (navItem) {
        navItem.classList.add('active');
    }
    
    // Load section data
    loadSectionData(sectionName);
}

function loadSectionData(sectionName) {
    switch(sectionName) {
        case 'dashboard':
            loadDashboard();
            break;
        case 'directory':
            loadDirectory();
            break;
        case 'council':
            loadCouncil();
            break;
        case 'bylaws':
            loadBylaws();
            break;
        case 'meetings':
            loadMeetings();
            break;
        case 'renovations':
            loadRenovations();
            break;
        case 'admin':
            loadAdminDashboard();
            break;
    }
}

// Data loading functions
async function loadDashboard() {
    // Load recent activity
    const recentActivity = document.getElementById('recentActivity');
    if (recentActivity) {
        recentActivity.innerHTML = `
            <div class="text-sm text-gray-600">
                <div class="mb-2">• Welcome to Avondale NW 3332 Strata Handbook</div>
                <div class="mb-2">• Use the navigation to explore different sections</div>
                <div class="mb-2">• Contact council for any questions</div>
            </div>
        `;
    }
}

async function loadDirectory() {
    const directoryList = document.getElementById('directoryList');
    if (!directoryList) return;

    try {
        const response = await fetch(`${API_BASE}/users/directory`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const directory = await response.json();
            directoryList.innerHTML = directory.map(person => `
                <div class="col-lg-4 col-md-6">
                    <div class="card h-100 shadow-sm border-0">
                        <div class="card-body text-center">
                            <i class="fas fa-user fa-2x text-primary mb-3"></i>
                            <h3 class="card-title h6 fw-bold">${person.name}</h3>
                            <p class="text-muted mb-2">Unit ${person.unit_number}</p>
                            ${person.council_position ? `<span class="badge bg-primary mb-2">${person.council_position}</span>` : ''}
                            ${person.phone_number ? `<p class="text-muted small mb-1"><i class="fas fa-phone me-1"></i>${person.phone_number}</p>` : ''}
                            ${person.email ? `<p class="text-muted small"><i class="fas fa-envelope me-1"></i>${person.email}</p>` : ''}
                        </div>
                    </div>
                </div>
            `).join('');
        } else {
            directoryList.innerHTML = '<div class="text-red-600">Failed to load directory</div>';
        }
    } catch (error) {
        console.error('Directory load error:', error);
        directoryList.innerHTML = '<div class="text-red-600">Error loading directory</div>';
    }
}

async function loadCouncil() {
    const councilList = document.getElementById('councilList');
    if (!councilList) return;

    try {
        const response = await fetch(`${API_BASE}/council`);
        if (response.ok) {
            const council = await response.json();
            councilList.innerHTML = council.map(member => `
                <div class="col-lg-4 col-md-6">
                    <div class="card h-100 shadow-sm border-0">
                        <div class="card-body text-center">
                            <i class="fas fa-user-tie fa-2x text-success mb-3"></i>
                            <h3 class="card-title h6 fw-bold">${member.user.first_name} ${member.user.last_name}</h3>
                            <span class="badge bg-success mb-2">${member.position}</span>
                            <p class="text-muted mb-2">Unit ${member.user.unit_number}</p>
                            ${member.duties ? `<p class="text-muted small mb-2">${member.duties}</p>` : ''}
                            ${member.contact_info ? `<p class="text-muted small"><i class="fas fa-info-circle me-1"></i>${member.contact_info}</p>` : ''}
                        </div>
                    </div>
                </div>
            `).join('');
        } else {
            councilList.innerHTML = '<div class="text-red-600">Failed to load council information</div>';
        }
    } catch (error) {
        console.error('Council load error:', error);
        councilList.innerHTML = '<div class="text-red-600">Error loading council information</div>';
    }
}

async function loadBylaws() {
    const bylawsList = document.getElementById('bylawsList');
    if (!bylawsList) return;

    try {
        const response = await fetch(`${API_BASE}/bylaws`);
        if (response.ok) {
            const bylaws = await response.json();
            bylawsList.innerHTML = bylaws.map(bylaw => `
                <div class="card mb-4 shadow-sm border-0">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-3">
                            <h3 class="card-title h5 fw-bold">${bylaw.title}</h3>
                            ${bylaw.category ? `<span class="badge bg-info">${bylaw.category}</span>` : ''}
                        </div>
                        <div class="text-muted mb-3" style="white-space: pre-wrap;">${bylaw.content}</div>
                        ${bylaw.document_url ? `<a href="${bylaw.document_url}" class="btn btn-outline-primary btn-sm"><i class="fas fa-file-alt me-1"></i>View Document</a>` : ''}
                    </div>
                </div>
            `).join('');
        } else {
            bylawsList.innerHTML = '<div class="text-red-600">Failed to load bylaws</div>';
        }
    } catch (error) {
        console.error('Bylaws load error:', error);
        bylawsList.innerHTML = '<div class="text-red-600">Error loading bylaws</div>';
    }
}

async function loadMeetings() {
    const meetingsList = document.getElementById('meetingsList');
    if (!meetingsList) return;

    try {
        const response = await fetch(`${API_BASE}/council/meetings`);
        if (response.ok) {
            const meetings = await response.json();
            meetingsList.innerHTML = meetings.map(meeting => `
                <div class="card mb-4 shadow-sm border-0">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-3">
                            <h3 class="card-title h5 fw-bold">${meeting.title}</h3>
                            <span class="badge bg-warning text-dark">${new Date(meeting.date).toLocaleDateString()}</span>
                        </div>
                        ${meeting.location ? `<p class="text-muted mb-2"><i class="fas fa-map-marker-alt me-1"></i>${meeting.location}</p>` : ''}
                        ${meeting.agenda ? `<div class="mb-3"><strong class="text-primary">Agenda:</strong><div class="text-muted mt-1">${meeting.agenda}</div></div>` : ''}
                        ${meeting.notes ? `<div><strong class="text-primary">Notes:</strong><div class="text-muted mt-1">${meeting.notes}</div></div>` : ''}
                    </div>
                </div>
            `).join('');
        } else {
            meetingsList.innerHTML = '<div class="text-red-600">Failed to load meetings</div>';
        }
    } catch (error) {
        console.error('Meetings load error:', error);
        meetingsList.innerHTML = '<div class="text-red-600">Error loading meetings</div>';
    }
}

async function loadRenovations() {
    const renovationsList = document.getElementById('renovationsList');
    if (!renovationsList) return;

    try {
        const response = await fetch(`${API_BASE}/bylaws/renovations`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });

        if (response.ok) {
            const renovations = await response.json();
            if (renovations.length === 0) {
                renovationsList.innerHTML = '<div class="text-gray-500">No renovation applications found.</div>';
            } else {
                renovationsList.innerHTML = renovations.map(app => `
                    <div class="card mb-4 shadow-sm border-0">
                        <div class="card-body">
                            <div class="d-flex justify-content-between align-items-start mb-3">
                                <div>
                                    <h3 class="card-title h6 fw-bold">${app.project_type}</h3>
                                    <p class="text-muted mb-2">${app.description}</p>
                                    <small class="text-muted">
                                        <i class="fas fa-calendar me-1"></i>Submitted: ${new Date(app.created_at).toLocaleDateString()}
                                    </small>
                                </div>
                                <span class="status-${app.status}">${app.status}</span>
                            </div>
                            ${app.council_review ? `<div class="mb-2"><strong class="text-primary">Council Review:</strong> <span class="text-muted">${app.council_review}</span></div>` : ''}
                            ${app.final_inspection ? `<div><strong class="text-primary">Final Inspection:</strong> <span class="text-muted">${app.final_inspection}</span></div>` : ''}
                        </div>
                    </div>
                `).join('');
            }
        } else {
            renovationsList.innerHTML = '<div class="text-red-600">Failed to load renovation applications</div>';
        }
    } catch (error) {
        console.error('Renovations load error:', error);
        renovationsList.innerHTML = '<div class="text-red-600">Error loading renovation applications</div>';
    }
}

function loadAdminDashboard() {
    // Admin dashboard is already loaded in HTML
}

// Modal functions
function showModal(content) {
    const modalOverlay = document.getElementById('modalOverlay');
    const modalContent = document.getElementById('modalContent');
    
    modalContent.innerHTML = content;
    modalOverlay.classList.remove('d-none');
    
    // Initialize Bootstrap modal
    const modal = new bootstrap.Modal(modalOverlay);
    modal.show();
    
    // Close modal when clicking overlay
    modalOverlay.addEventListener('click', function(e) {
        if (e.target === modalOverlay) {
            hideModal();
        }
    });
}

function hideModal() {
    const modalOverlay = document.getElementById('modalOverlay');
    const modal = bootstrap.Modal.getInstance(modalOverlay);
    if (modal) {
        modal.hide();
    }
    modalOverlay.classList.add('d-none');
}

function showNewRenovationModal() {
    const modalContent = `
        <div class="modal-header">
            <h5 class="modal-title">
                <i class="fas fa-plus me-2"></i>New Renovation Application
            </h5>
            <button type="button" class="btn-close btn-close-white" onclick="hideModal()"></button>
        </div>
        <div class="modal-body">
            <form id="renovationForm">
                <div class="mb-3">
                    <label class="form-label fw-semibold">Project Type</label>
                    <select class="form-select" name="project_type" required>
                        <option value="">Select project type</option>
                        <option value="Kitchen Renovation">Kitchen Renovation</option>
                        <option value="Bathroom Renovation">Bathroom Renovation</option>
                        <option value="Flooring">Flooring</option>
                        <option value="Painting">Painting</option>
                        <option value="Windows/Doors">Windows/Doors</option>
                        <option value="Other">Other</option>
                    </select>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-semibold">Description</label>
                    <textarea class="form-control" name="description" rows="4" required placeholder="Describe your renovation project..."></textarea>
                </div>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label class="form-label fw-semibold">Start Date</label>
                        <input type="date" class="form-control" name="start_date">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label class="form-label fw-semibold">End Date</label>
                        <input type="date" class="form-control" name="end_date">
                    </div>
                </div>
            </form>
        </div>
        <div class="modal-footer">
            <button type="button" class="btn btn-secondary" onclick="hideModal()">
                <i class="fas fa-times me-1"></i>Cancel
            </button>
            <button type="submit" form="renovationForm" class="btn btn-primary">
                <i class="fas fa-paper-plane me-1"></i>Submit Application
            </button>
        </div>
    `;
    
    showModal(modalContent);
    
    // Handle form submission
    document.getElementById('renovationForm').addEventListener('submit', handleRenovationSubmit);
}

async function handleRenovationSubmit(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const data = {
        project_type: formData.get('project_type'),
        description: formData.get('description'),
        start_date: formData.get('start_date') || null,
        end_date: formData.get('end_date') || null
    };
    
    try {
        const response = await fetch(`${API_BASE}/bylaws/renovations`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            hideModal();
            loadRenovations();
            showNotification('Application submitted successfully!', 'success');
        } else {
            const error = await response.json();
            showNotification(error.error || 'Failed to submit application', 'error');
        }
    } catch (error) {
        console.error('Renovation submit error:', error);
        showNotification('Network error. Please try again.', 'error');
    }
}

// Admin functions
function showAdminSection(section) {
    switch(section) {
        case 'users':
            showUserManagement();
            break;
        case 'bylaws':
            showBylawManagement();
            break;
        case 'council':
            showCouncilManagement();
            break;
    }
}

function showUserManagement() {
    const modalContent = `
        <div class="p-6">
            <h3 class="text-lg font-semibold text-gray-900 mb-4">User Management</h3>
            <div id="userManagementContent">
                <div class="text-gray-500">Loading users...</div>
            </div>
        </div>
    `;
    
    showModal(modalContent);
    loadUsersForAdmin();
}

async function loadUsersForAdmin() {
    try {
        const response = await fetch(`${API_BASE}/admin/users`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            const users = await response.json();
            const content = document.getElementById('userManagementContent');
            content.innerHTML = `
                <div class="space-y-4">
                    ${users.map(user => `
                        <div class="border p-3 rounded">
                            <div class="flex justify-between items-center">
                                <div>
                                    <h4 class="font-medium">${user.first_name} ${user.last_name}</h4>
                                    <p class="text-sm text-gray-600">${user.email} - Unit ${user.unit_number}</p>
                                    <span class="text-xs px-2 py-1 rounded ${user.role === 'admin' ? 'bg-red-100 text-red-800' : user.role === 'council_member' ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'}">${user.role}</span>
                                </div>
                                <div class="space-x-2">
                                    <button onclick="editUser(${user.id})" class="text-blue-600 hover:text-blue-800 text-sm">Edit</button>
                                    <button onclick="deleteUser(${user.id})" class="text-red-600 hover:text-red-800 text-sm">Delete</button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            `;
        }
    } catch (error) {
        console.error('Load users error:', error);
    }
}

function showBylawManagement() {
    const modalContent = `
        <div class="p-6">
            <h3 class="text-lg font-semibold text-gray-900 mb-4">Bylaw Management</h3>
            <button onclick="showNewBylawForm()" class="btn-primary mb-4">Add New Bylaw</button>
            <div id="bylawManagementContent">
                <div class="text-gray-500">Loading bylaws...</div>
            </div>
        </div>
    `;
    
    showModal(modalContent);
    loadBylawsForAdmin();
}

async function loadBylawsForAdmin() {
    try {
        const response = await fetch(`${API_BASE}/bylaws`);
        if (response.ok) {
            const bylaws = await response.json();
            const content = document.getElementById('bylawManagementContent');
            content.innerHTML = `
                <div class="space-y-4">
                    ${bylaws.map(bylaw => `
                        <div class="border p-3 rounded">
                            <div class="flex justify-between items-start">
                                <div>
                                    <h4 class="font-medium">${bylaw.title}</h4>
                                    <p class="text-sm text-gray-600">${bylaw.category || 'No category'}</p>
                                </div>
                                <div class="space-x-2">
                                    <button onclick="editBylaw(${bylaw.id})" class="text-blue-600 hover:text-blue-800 text-sm">Edit</button>
                                    <button onclick="deleteBylaw(${bylaw.id})" class="text-red-600 hover:text-red-800 text-sm">Delete</button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            `;
        }
    } catch (error) {
        console.error('Load bylaws error:', error);
    }
}

function showCouncilManagement() {
    const modalContent = `
        <div class="p-6">
            <h3 class="text-lg font-semibold text-gray-900 mb-4">Council Management</h3>
            <div id="councilManagementContent">
                <div class="text-gray-500">Loading council members...</div>
            </div>
        </div>
    `;
    
    showModal(modalContent);
    loadCouncilForAdmin();
}

async function loadCouncilForAdmin() {
    try {
        const response = await fetch(`${API_BASE}/council`);
        if (response.ok) {
            const council = await response.json();
            const content = document.getElementById('councilManagementContent');
            content.innerHTML = `
                <div class="space-y-4">
                    ${council.map(member => `
                        <div class="border p-3 rounded">
                            <div class="flex justify-between items-center">
                                <div>
                                    <h4 class="font-medium">${member.user.first_name} ${member.user.last_name}</h4>
                                    <p class="text-sm text-blue-600">${member.position}</p>
                                    <p class="text-sm text-gray-600">Unit ${member.user.unit_number}</p>
                                </div>
                                <div class="space-x-2">
                                    <button onclick="editCouncilMember(${member.id})" class="text-blue-600 hover:text-blue-800 text-sm">Edit</button>
                                    <button onclick="deleteCouncilMember(${member.id})" class="text-red-600 hover:text-red-800 text-sm">Remove</button>
                                </div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            `;
        }
    } catch (error) {
        console.error('Load council error:', error);
    }
}

// Utility functions
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `position-fixed top-0 end-0 p-3 m-3 rounded shadow-lg z-3 alert alert-${type === 'success' ? 'success' : type === 'error' ? 'danger' : 'info'} alert-dismissible fade show`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// Placeholder functions for admin actions
function editUser(userId) {
    showNotification('Edit user functionality coming soon!', 'info');
}

function deleteUser(userId) {
    if (confirm('Are you sure you want to delete this user?')) {
        showNotification('Delete user functionality coming soon!', 'info');
    }
}

function editBylaw(bylawId) {
    showNotification('Edit bylaw functionality coming soon!', 'info');
}

function deleteBylaw(bylawId) {
    if (confirm('Are you sure you want to delete this bylaw?')) {
        showNotification('Delete bylaw functionality coming soon!', 'info');
    }
}

function editCouncilMember(memberId) {
    showNotification('Edit council member functionality coming soon!', 'info');
}

function deleteCouncilMember(memberId) {
    if (confirm('Are you sure you want to remove this council member?')) {
        showNotification('Remove council member functionality coming soon!', 'info');
    }
}
