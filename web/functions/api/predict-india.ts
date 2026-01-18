/**
 * India Income Prediction API (District-level Proxy-based)
 * 
 * Predicts relative income levels for Indian districts using socioeconomic proxies.
 * 
 * Key Differences from US Prediction:
 * - Uses districts (not PIN codes)
 * - Returns Relative Income Index (0-100), not absolute ₹ values
 * - Uses proxy features: literacy, infrastructure, nightlights
 * - Lower confidence claims (no "95% accuracy" statements)
 * 
 * Output Format:
 * - Income Level: Low / Middle / Upper-Middle / High
 * - Relative Index: 0-100 scale
 * - Confidence: Low / Medium / High
 * - Disclaimer about proxy-based nature
 */

interface PredictionRequest {
  state: string;
  district: string;
}

interface IndiaPrediction {
  region: string;
  state: string;
  district: string;
  incomeIndex: number;
  incomeLevel: string;
  confidence: string;
  confidenceScore: number;
  method: string;
  disclaimer: string;
}

// Mock data for demo purposes
// In production, this would call Python backend
const INDIA_MOCK_DATA: Record<string, Record<string, any>> = {
  'Maharashtra': {
    'Mumbai': { index: 82, level: 'High', confidence: 'High' },
    'Pune': { index: 75, level: 'Upper-Middle', confidence: 'High' },
    'Nagpur': { index: 58, level: 'Middle', confidence: 'Medium' },
    'Nashik': { index: 55, level: 'Middle', confidence: 'Medium' },
  },
  'Karnataka': {
    'Bangalore Urban': { index: 78, level: 'Upper-Middle', confidence: 'High' },
    'Mysore': { index: 62, level: 'Upper-Middle', confidence: 'Medium' },
    'Mangalore': { index: 64, level: 'Upper-Middle', confidence: 'Medium' },
  },
  'Tamil Nadu': {
    'Chennai': { index: 76, level: 'Upper-Middle', confidence: 'High' },
    'Coimbatore': { index: 68, level: 'Upper-Middle', confidence: 'Medium' },
    'Madurai': { index: 54, level: 'Middle', confidence: 'Medium' },
  },
  'Kerala': {
    'Thiruvananthapuram': { index: 70, level: 'Upper-Middle', confidence: 'Medium' },
    'Kochi': { index: 72, level: 'Upper-Middle', confidence: 'Medium' },
    'Kozhikode': { index: 65, level: 'Upper-Middle', confidence: 'Medium' },
  },
  'Gujarat': {
    'Ahmedabad': { index: 73, level: 'Upper-Middle', confidence: 'High' },
    'Surat': { index: 71, level: 'Upper-Middle', confidence: 'High' },
    'Vadodara': { index: 67, level: 'Upper-Middle', confidence: 'Medium' },
  },
  'Delhi': {
    'Central Delhi': { index: 85, level: 'High', confidence: 'High' },
    'South Delhi': { index: 87, level: 'High', confidence: 'High' },
    'North Delhi': { index: 66, level: 'Upper-Middle', confidence: 'Medium' },
  },
  'Rajasthan': {
    'Jaipur': { index: 61, level: 'Upper-Middle', confidence: 'Medium' },
    'Jodhpur': { index: 48, level: 'Middle', confidence: 'Medium' },
    'Udaipur': { index: 52, level: 'Middle', confidence: 'Medium' },
  },
  'Uttar Pradesh': {
    'Lucknow': { index: 56, level: 'Middle', confidence: 'Medium' },
    'Kanpur': { index: 50, level: 'Middle', confidence: 'Medium' },
    'Agra': { index: 47, level: 'Middle', confidence: 'Medium' },
    'Varanasi': { index: 44, level: 'Middle', confidence: 'Low' },
  },
  'West Bengal': {
    'Kolkata': { index: 69, level: 'Upper-Middle', confidence: 'High' },
    'Howrah': { index: 60, level: 'Upper-Middle', confidence: 'Medium' },
    'Darjeeling': { index: 53, level: 'Middle', confidence: 'Low' },
  },
};

/**
 * Get prediction for India district using mock data
 * 
 * In production, this would:
 * 1. Call Python backend with district info
 * 2. Python loads india_model.pkl and scaler_india.pkl
 * 3. Maps district -> feature vector
 * 4. Predicts and returns relative index
 */
function getPrediction(state: string, district: string): IndiaPrediction | null {
  const stateData = INDIA_MOCK_DATA[state];
  if (!stateData) return null;
  
  const districtData = stateData[district];
  if (!districtData) return null;
  
  return {
    region: 'INDIA',
    state,
    district,
    incomeIndex: districtData.index,
    incomeLevel: districtData.level,
    confidence: districtData.confidence,
    confidenceScore: districtData.confidence === 'High' ? 0.85 : 
                     districtData.confidence === 'Medium' ? 0.65 : 0.45,
    method: 'Proxy-based ML',
    disclaimer: 'India predictions use socioeconomic proxies and represent relative income indices, not absolute income.',
  };
}

/**
 * Cloudflare Pages Function Handler
 */
export async function onRequestPost(context: any) {
  try {
    const request = context.request;
    const body: PredictionRequest = await request.json();
    
    const { state, district } = body;
    
    // Validate inputs
    if (!state || !district) {
      return new Response(JSON.stringify({
        success: false,
        error: 'Both state and district are required',
      }), {
        status: 400,
        headers: { 'Content-Type': 'application/json' },
      });
    }
    
    // Get prediction
    const prediction = getPrediction(state, district);
    
    if (!prediction) {
      // Get available states
      const availableStates = Object.keys(INDIA_MOCK_DATA);
      
      return new Response(JSON.stringify({
        success: false,
        error: `District not found: ${state} - ${district}`,
        availableStates,
        hint: 'Try: Maharashtra - Mumbai, Karnataka - Bangalore Urban, Tamil Nadu - Chennai',
      }), {
        status: 404,
        headers: { 'Content-Type': 'application/json' },
      });
    }
    
    // Return successful prediction
    return new Response(JSON.stringify({
      success: true,
      data: prediction,
    }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    });
    
  } catch (error: any) {
    return new Response(JSON.stringify({
      success: false,
      error: 'Internal server error',
      message: error.message,
    }), {
      status: 500,
      headers: { 'Content-Type': 'application/json' },
    });
  }
}

/**
 * GET endpoint to list available states and districts
 */
export async function onRequestGet(context: any) {
  const statesWithDistricts: Record<string, string[]> = {};
  
  for (const [state, districts] of Object.entries(INDIA_MOCK_DATA)) {
    statesWithDistricts[state] = Object.keys(districts);
  }
  
  return new Response(JSON.stringify({
    success: true,
    data: {
      states: Object.keys(INDIA_MOCK_DATA).sort(),
      statesWithDistricts,
      totalStates: Object.keys(INDIA_MOCK_DATA).length,
      totalDistricts: Object.values(INDIA_MOCK_DATA).reduce((sum, d) => sum + Object.keys(d).length, 0),
    },
  }), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  });
}
