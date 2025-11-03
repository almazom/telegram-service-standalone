/**
 * Telegram Service SDK - JavaScript/Node.js
 * Complete JavaScript SDK for Telegram Service Multi-User API
 * 
 * @version 1.0.0
 * @author Telegram Service Team
 * @license MIT
 */

const axios = require('axios');

/**
 * Custom error classes for different API error types
 */
class TelegramServiceError extends Error {
    constructor(message, code = 'UNKNOWN_ERROR') {
        super(message);
        this.name = 'TelegramServiceError';
        this.code = code;
    }
}

class AuthenticationError extends TelegramServiceError {
    constructor(message, code = 'AUTHENTICATION_ERROR') {
        super(message, code);
        this.name = 'AuthenticationError';
    }
}

class ValidationError extends TelegramServiceError {
    constructor(message, code = 'VALIDATION_ERROR') {
        super(message, code);
        this.name = 'ValidationError';
    }
}

class RateLimitError extends TelegramServiceError {
    constructor(message, retryAfter = 60, code = 'RATE_LIMIT_EXCEEDED') {
        super(message, code);
        this.name = 'RateLimitError';
        this.retryAfter = retryAfter;
    }
}

/**
 * Telegram Service Client
 * 
 * Complete client library for managing multiple Telegram users with
 * secure authentication, role-based authorization, and comprehensive
 * audit logging.
 * 
 * @example
 * const client = new TelegramServiceClient({
 *     baseUrl: 'https://api.telegram-service.com/v1',
 *     apiKey: 'your_api_key'
 * });
 * 
 * // Login
 * await client.login('username', 'password');
 * 
 * // Create user
 * const user = await client.createUser({
 *     username: 'alice',
 *     phoneNumber: '+1234567890',
 *     displayName: 'Alice Johnson'
 * });
 * 
 * // Send message
 * const message = await client.sendMessage({
 *     channel: '@example_channel',
 *     message: 'Hello from API!',
 *     userContext: 'alice'
 * });
 */
class TelegramServiceClient {
    /**
     * Create a new Telegram Service client
     * 
     * @param {Object} config - Client configuration
     * @param {string} config.baseUrl - API base URL
     * @param {string} config.apiKey - Optional API key for enhanced security
     * @param {number} config.timeout - Request timeout in milliseconds (default: 30000)
     * @param {Object} config.axiosConfig - Additional axios configuration
     */
    constructor(config = {}) {
        this.baseUrl = config.baseUrl?.replace(/\/$/, '') || 'https://api.telegram-service.com/v1';
        this.apiKey = config.apiKey;
        this.timeout = config.timeout || 30000;
        this.axiosConfig = config.axiosConfig || {};
        
        // Token management
        this.accessToken = null;
        this.refreshToken = null;
        this.tokenExpiresAt = null;
        
        // Create axios instance
        this.axios = axios.create({
            baseURL: this.baseUrl,
            timeout: this.timeout,
            headers: {
                'Content-Type': 'application/json',
                'User-Agent': 'TelegramService-JavaScriptSDK/1.0.0'
            },
            ...this.axiosConfig
        });
        
        // Add API key if provided
        if (this.apiKey) {
            this.axios.defaults.headers.common['X-API-Key'] = this.apiKey;
        }
        
        // Add response interceptor for error handling
        this.axios.interceptors.response.use(
            response => response,
            error => this.handleError(error)
        );
    }
    
    /**
     * Handle API errors and convert to appropriate error types
         * @private
     */
    handleError(error) {
        if (error.response) {
            const { status, data, headers } = error.response;
            
            // Extract error details
            const errorData = data?.error || {};
            const errorCode = errorData.code || 'UNKNOWN_ERROR';
            const errorMessage = errorData.message || 'An error occurred';
            
            // Handle different status codes
            switch (status) {
                case 400:
                    throw new ValidationError(errorMessage, errorCode);
                    
                case 401:
                    throw new AuthenticationError(errorMessage, errorCode);
                    
                case 403:
                    throw new TelegramServiceError(errorMessage, errorCode);
                    
                case 404:
                    throw new TelegramServiceError(errorMessage, errorCode);
                    
                case 429:
                    const retryAfter = parseInt(headers['retry-after']) || 60;
                    throw new RateLimitError(errorMessage, retryAfter, errorCode);
                    
                default:
                    throw new TelegramServiceError(errorMessage, errorCode);
            }
        } else if (error.request) {
            // Request made but no response received
            throw new TelegramServiceError('Network error: No response received', 'NETWORK_ERROR');
        } else {
            // Something else happened
            throw new TelegramServiceError(error.message || 'Unknown error occurred', 'UNKNOWN_ERROR');
        }
    }
    
    /**
     * Make authenticated API request
     * @private
     */
    async makeRequest(method, endpoint, data = null, params = null, authenticated = true) {
        const config = {
            method: method.toLowerCase(),
            url: endpoint,
            data,
            params
        };
        
        // Add authentication if required
        if (authenticated) {
            if (!this.accessToken) {
                throw new AuthenticationError('Access token required. Please login first.');
            }
            
            config.headers = {
                ...config.headers,
                'Authorization': `Bearer ${this.accessToken}`
            };
        }
        
        try {
            const response = await this.axios(config);
            
            // Check API response success
            if (!response.data?.success) {
                const error = response.data?.error || {};
                throw new TelegramServiceError(
                    error.message || 'API request failed',
                    error.code || 'API_ERROR'
                );
            }
            
            return response.data;
        } catch (error) {
            // Re-throw custom errors
            throw error;
        }
    }
    
    /**
     * Authenticate user and obtain access token
     * 
     * @param {string} username - User's username
     * @param {string} password - User's password
     * @param {string} twoFactorCode - Optional 2FA code
     * @returns {Promise<Object>} Login response with tokens and user info
     */
    async login(username, password, twoFactorCode = null) {
        const data = {
            username,
            password
        };
        
        if (twoFactorCode) {
            data.two_factor_code = twoFactorCode;
        }
        
        const response = await this.makeRequest('POST', '/auth/login', data, null, false);
        
        // Store tokens
        if (response.data) {
            const tokenData = response.data;
            this.accessToken = tokenData.access_token;
            this.refreshToken = tokenData.refresh_token;
            
            // Calculate token expiration
            const expiresIn = tokenData.expires_in || 86400; // Default 24 hours
            this.tokenExpiresAt = new Date(Date.now() + expiresIn * 1000);
        }
        
        return response;
    }
    
    /**
     * Logout current user and invalidate tokens
     * 
     * @returns {Promise<Object>} Logout response
     */
    async logout() {
        const response = await this.makeRequest('POST', '/auth/logout');
        
        // Clear tokens
        this.accessToken = null;
        this.refreshToken = null;
        this.tokenExpiresAt = null;
        
        // Remove authorization header
        delete this.axios.defaults.headers.common['Authorization'];
        
        return response;
    }
    
    /**
     * Refresh access token using refresh token
     * 
     * @returns {Promise<Object>} Token refresh response
     */
    async refreshToken() {
        if (!this.refreshToken) {
            throw new AuthenticationError('No refresh token available');
        }
        
        const data = { refresh_token: this.refreshToken };
        const response = await this.makeRequest('POST', '/auth/refresh', data);
        
        // Update tokens
        if (response.data) {
            const tokenData = response.data;
            this.accessToken = tokenData.access_token;
            
            if (tokenData.refresh_token) {
                this.refreshToken = tokenData.refresh_token;
            }
            
            // Update expiration
            const expiresIn = tokenData.expires_in || 86400;
            this.tokenExpiresAt = new Date(Date.now() + expiresIn * 1000);
        }
        
        return response;
    }
    
    /**
     * Check if current access token is expired
     * 
     * @returns {boolean} True if token is expired
     */
    isTokenExpired() {
        if (!this.tokenExpiresAt) {
            return true;
        }
        return new Date() >= this.tokenExpiresAt;
    }
    
    /**
     * List all users with optional filtering
     * 
     * @param {Object} options - Filtering options
     * @param {number} options.page - Page number (default: 1)
     * @param {number} options.limit - Users per page (default: 20)
     * @param {string} options.authorizationLevel - Filter by level (admin/manager/user)
     * @param {boolean} options.isActive - Filter by active status
     * @returns {Promise<Object>} User list with pagination
     */
    async listUsers(options = {}) {
        const params = {
            page: options.page || 1,
            limit: options.limit || 20
        };
        
        if (options.authorizationLevel) {
            params.authorization_level = options.authorizationLevel;
        }
        
        if (options.isActive !== undefined) {
            params.is_active = options.isActive;
        }
        
        return await this.makeRequest('GET', '/users', null, params);
    }
    
    /**
     * Create new user
     * 
     * @param {Object} userData - User creation data
     * @param {string} userData.username - Unique username
     * @param {string} userData.phoneNumber - Phone number in E.164 format
     * @param {string} userData.displayName - Display name
     * @param {string} userData.apiId - Telegram API ID
     * @param {string} userData.apiHash - Telegram API Hash
     * @param {string} userData.authorizationLevel - User level (admin/manager/user)
     * @returns {Promise<Object>} Created user details
     */
    async createUser(userData) {
        const required = ['username', 'phoneNumber', 'displayName'];
        
        for (const field of required) {
            if (!userData[field]) {
                throw new ValidationError(`Missing required field: ${field}`);
            }
        }
        
        const data = {
            username: userData.username,
            phone_number: userData.phoneNumber,
            display_name: userData.displayName,
            authorization_level: userData.authorizationLevel || 'user'
        };
        
        if (userData.apiId) data.api_id = userData.apiId;
        if (userData.apiHash) data.api_hash = userData.apiHash;
        
        return await this.makeRequest('POST', '/users', data);
    }
    
    /**
     * Get user details
     * 
     * @param {string} username - Username to retrieve
     * @returns {Promise<Object>} User details
     */
    async getUser(username) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        return await this.makeRequest('GET', `/users/${username}`);
    }
    
    /**
     * Update user information
     * 
     * @param {string} username - Username to update
     * @param {Object} updates - Fields to update
     * @param {string} updates.phoneNumber - Phone number
     * @param {string} updates.displayName - Display name
     * @param {string} updates.authorizationLevel - Authorization level
     * @param {boolean} updates.isActive - Active status
     * @param {string} updates.apiId - API ID
     * @param {string} updates.apiHash - API Hash
     * @returns {Promise<Object>} Updated user details
     */
    async updateUser(username, updates) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        const allowedFields = ['phoneNumber', 'displayName', 'authorizationLevel', 
                              'isActive', 'apiId', 'apiHash'];
        
        const data = {};
        for (const [key, value] of Object.entries(updates)) {
            const apiKey = key.replace(/[A-Z]/g, letter => `_${letter.toLowerCase()}`);
            if (allowedFields.includes(key)) {
                data[apiKey] = value;
            }
        }
        
        if (Object.keys(data).length === 0) {
            throw new ValidationError('No valid fields to update');
        }
        
        return await this.makeRequest('PUT', `/users/${username}`, data);
    }
    
    /**
     * Delete user (requires confirmation)
     * 
     * @param {string} username - Username to delete
     * @returns {Promise<Object>} Deletion confirmation
     */
    async deleteUser(username) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        return await this.makeRequest('DELETE', `/users/${username}`, null, { confirm: true });
    }
    
    /**
     * Start phone verification process
     * 
     * @param {string} username - Username to verify
     * @param {Object} options - Verification options
     * @param {string} options.apiId - Optional API ID
     * @param {string} options.apiHash - Optional API Hash
     * @returns {Promise<Object>} Verification initiation response
     */
    async startVerification(username, options = {}) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        const data = {};
        if (options.apiId) data.api_id = options.apiId;
        if (options.apiHash) data.api_hash = options.apiHash;
        
        return await this.makeRequest('POST', `/users/${username}/verification/start`, data);
    }
    
    /**
     * Complete phone verification
     * 
     * @param {string} username - Username being verified
     * @param {string} verificationCode - 5-6 digit verification code
     * @param {string} password - Optional 2FA password
     * @returns {Promise<Object>} Verification completion response
     */
    async completeVerification(username, verificationCode, password = null) {
        if (!username || !verificationCode) {
            throw new ValidationError('Username and verification code are required');
        }
        
        const data = { verification_code: verificationCode };
        if (password) data.password = password;
        
        return await this.makeRequest('POST', `/users/${username}/verification/complete`, data);
    }
    
    /**
     * Get verification status
     * 
     * @param {string} username - Username to check
     * @returns {Promise<Object>} Current verification status
     */
    async getVerificationStatus(username) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        return await this.makeRequest('GET', `/users/${username}/verification/status`);
    }
    
    /**
     * Revoke user session
     * 
     * @param {string} username - Username whose session to revoke
     * @returns {Promise<Object>} Session revocation confirmation
     */
    async revokeSession(username) {
        if (!username) {
            throw new ValidationError('Username is required');
        }
        
        return await this.makeRequest('POST', `/users/${username}/verification/revoke`);
    }
    
    /**
     * Send message to Telegram channel
     * 
     * @param {Object} messageData - Message data
     * @param {string} messageData.channel - Channel name (with or without @)
     * @param {string} messageData.message - Message content (max 4096 chars)
     * @param {string} messageData.userContext - Username performing the operation
     * @param {string} messageData.mediaUrl - Optional media URL to attach
     * @param {boolean} messageData.silent - Send silently (no notification)
     * @returns {Promise<Object>} Message sending confirmation
     */
    async sendMessage(messageData) {
        const required = ['channel', 'message', 'userContext'];
        
        for (const field of required) {
            if (!messageData[field]) {
                throw new ValidationError(`Missing required field: ${field}`);
            }
        }
        
        const data = {
            channel: messageData.channel,
            message: messageData.message,
            user_context: messageData.userContext,
            silent: messageData.silent || false
        };
        
        if (messageData.mediaUrl) data.media_url = messageData.mediaUrl;
        
        return await this.makeRequest('POST', '/telegram/send', data);
    }
    
    /**
     * Fetch messages from Telegram channel
     * 
     * @param {Object} options - Fetch options
     * @param {string} options.channel - Channel name (with or without @)
     * @param {number} options.limit - Maximum messages to fetch (1-1000)
     * @param {number} options.offsetId - Message ID to start from (0 for latest)
     * @param {string} options.userContext - Username performing the operation
     * @param {boolean} options.useAnchor - Use temporal anchoring
     * @returns {Promise<Object>} Fetched messages
     */
    async fetchMessages(options) {
        const required = ['channel'];
        
        for (const field of required) {
            if (!options[field]) {
                throw new ValidationError(`Missing required field: ${field}`);
            }
        }
        
        const params = {
            channel: options.channel,
            limit: options.limit || 100,
            offset_id: options.offsetId || 0,
            use_anchor: options.useAnchor !== false
        };
        
        if (options.userContext) params.user_context = options.userContext;
        
        return await this.makeRequest('GET', '/telegram/fetch', null, params);
    }
    
    /**
     * Read filtered messages
     * 
     * @param {Object} options - Read options
     * @param {string} options.channel - Channel name (with or without @)
     * @param {string} options.filterType - Filter type (today/yesterday/week/month/all)
     * @param {string} options.search - Search term for message content
     * @param {string} options.userContext - Username performing the operation
     * @param {string} options.fromDate - Filter from date (ISO 8601)
     * @param {string} options.toDate - Filter to date (ISO 8601)
     * @returns {Promise<Object>} Filtered messages
     */
    async readMessages(options) {
        const required = ['channel'];
        
        for (const field of required) {
            if (!options[field]) {
                throw new ValidationError(`Missing required field: ${field}`);
            }
        }
        
        const params = {
            channel: options.channel,
            filter: options.filterType || 'today'
        };
        
        if (options.search) params.search = options.search;
        if (options.userContext) params.user_context = options.userContext;
        if (options.fromDate) params.from_date = options.fromDate;
        if (options.toDate) params.to_date = options.toDate;
        
        return await this.makeRequest('GET', '/telegram/read', null, params);
    }
    
    /**
     * Get audit logs with filtering
     * 
     * @param {Object} options - Filter options
     * @param {string} options.username - Filter by username
     * @param {string} options.operation - Filter by operation type
     * @param {string} options.startDate - Filter from date (ISO 8601)
     * @param {string} options.endDate - Filter to date (ISO 8601)
     * @param {boolean} options.successOnly - Show only successful operations
     * @param {number} options.limit - Maximum logs to return
     * @returns {Promise<Object>} Audit logs
     */
    async getAuditLogs(options = {}) {
        const params = { limit: options.limit || 100 };
        
        if (options.username) params.username = options.username;
        if (options.operation) params.operation = options.operation;
        if (options.startDate) params.start_date = options.startDate;
        if (options.endDate) params.end_date = options.endDate;
        if (options.successOnly !== undefined) params.success_only = options.successOnly;
        
        return await this.makeRequest('GET', '/audit/logs', null, params);
    }
    
    /**
     * Get audit statistics
     * 
     * @param {number} days - Number of days to analyze (1-365)
     * @returns {Promise<Object>} Operation statistics
     */
    async getAuditStatistics(days = 30) {
        return await this.makeRequest('GET', '/audit/statistics', null, { days });
    }
    
    /**
     * Get security events
     * 
     * @param {Object} options - Filter options
     * @param {string} options.severity - Filter by severity (low/medium/high/critical)
     * @param {number} options.limit - Maximum events to return
     * @returns {Promise<Object>} Security events
     */
    async getSecurityEvents(options = {}) {
        const params = { limit: options.limit || 50 };
        
        if (options.severity) params.severity = options.severity;
        
        return await this.makeRequest('GET', '/audit/security-events', null, params);
    }
}

// Convenience functions for quick usage

/**
 * Quick function to send a message without full client setup
 * 
 * @param {Object} config - Configuration object
 * @param {string} config.apiUrl - API base URL
 * @param {string} config.apiKey - API key for authentication
 * @param {string} config.channel - Channel to send to
 * @param {string} config.message - Message content
 * @param {string} config.userContext - User context
 * @param {string} config.username - Username (if not using API key)
 * @param {string} config.password - Password (if not using API key)
 * @returns {Promise<Object>} Message sending result
 */
async function quickSendMessage(config) {
    const client = new TelegramServiceClient({
        baseUrl: config.apiUrl,
        apiKey: config.apiKey
    });
    
    if (config.username && config.password) {
        await client.login(config.username, config.password);
    }
    
    return await client.sendMessage({
        channel: config.channel,
        message: config.message,
        userContext: config.userContext
    });
}

/**
 * Quick function to create a user
 * 
 * @param {Object} config - Configuration object
 * @param {string} config.apiUrl - API base URL
 * @param {string} config.username - Admin username
 * @param {string} config.password - Admin password
 * @param {string} config.newUsername - New user username
 * @param {string} config.phoneNumber - New user phone number
 * @param {string} config.displayName - New user display name
 * @param {string} config.apiId - Optional API ID
 * @param {string} config.apiHash - Optional API Hash
 * @returns {Promise<Object>} User creation result
 */
async function quickCreateUser(config) {
    const client = new TelegramServiceClient({ baseUrl: config.apiUrl });
    
    await client.login(config.username, config.password);
    
    return await client.createUser({
        username: config.newUsername,
        phoneNumber: config.phoneNumber,
        displayName: config.displayName,
        apiId: config.apiId,
        apiHash: config.apiHash
    });
}

// Export for Node.js
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        TelegramServiceClient,
        TelegramServiceError,
        AuthenticationError,
        ValidationError,
        RateLimitError,
        quickSendMessage,
        quickCreateUser
    };
}

// Export for ES6 modules
if (typeof exports !== 'undefined') {
    exports.TelegramServiceClient = TelegramServiceClient;
    exports.TelegramServiceError = TelegramServiceError;
    exports.AuthenticationError = AuthenticationError;
    exports.ValidationError = ValidationError;
    exports.RateLimitError = RateLimitError;
    exports.quickSendMessage = quickSendMessage;
    exports.quickCreateUser = quickCreateUser;
}

// Example usage and testing
if (require.main === module) {
    // Example usage
    console.log('Telegram Service JavaScript SDK Example');
    console.log('='.repeat(50));
    
    async function runExample() {
        const client = new TelegramServiceClient({
            baseUrl: 'https://api.telegram-service.com/v1',
            apiKey: 'your_api_key_here'
        });
        
        try {
            // Login
            console.log('1. Logging in...');
            const loginResult = await client.login('admin_user', 'admin_password');
            console.log(`✅ Logged in as ${loginResult.data.user.username}`);
            
            // Create user
            console.log('\n2. Creating user...');
            const userResult = await client.createUser({
                username: 'alice_demo',
                phoneNumber: '+1234567890',
                displayName: 'Alice Demo',
                apiId: '12345',
                apiHash: 'abcdef123456789'
            });
            console.log(`✅ Created user: ${userResult.data.username}`);
            
            // List users
            console.log('\n3. Listing users...');
            const users = await client.listUsers({ limit: 10 });
            console.log(`✅ Found ${users.data.users.length} users`);
            
            // Send message
            console.log('\n4. Sending message...');
            const message = await client.sendMessage({
                channel: '@test_channel',
                message: 'Hello from JavaScript SDK! 🚀',
                userContext: 'alice_demo'
            });
            console.log(`✅ Message sent with ID: ${message.data.message_id}`);
            
            // Get audit logs
            console.log('\n5. Getting audit logs...');
            const logs = await client.getAuditLogs({ limit: 5 });
            console.log(`✅ Found ${logs.data.logs.length} log entries`);
            
            console.log('\n🎉 All operations completed successfully!');
            
        } catch (error) {
            console.error(`❌ Error: ${error.message}`);
            if (error.code) {
                console.error(`   Code: ${error.code}`);
            }
        } finally {
            // Logout
            try {
                await client.logout();
                console.log('\n✅ Logged out successfully');
            } catch (error) {
                console.error('Logout error:', error.message);
            }
        }
    }
    
    // Run example if this file is executed directly
    runExample().catch(console.error);
}