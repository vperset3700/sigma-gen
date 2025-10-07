// API configuration utility
// Uses environment variables with fallback to localhost

const getApiBaseUrl = () => {
  // Try to get from React environment variable first
  const envUrl = process.env.REACT_APP_BACKEND_URL;
  
  if (envUrl) {
    console.log('🔧 Using API base URL from environment:', envUrl);
    return envUrl;
  }
  
  // Fallback to localhost
  const fallbackUrl = 'http://localhost:8000';
  console.log('⚠️ Using fallback API base URL:', fallbackUrl);
  return fallbackUrl;
};

export const API_BASE_URL = getApiBaseUrl();

// Log the final configuration on module load
console.log('📡 API Configuration initialized with base URL:', API_BASE_URL);

export default API_BASE_URL;
