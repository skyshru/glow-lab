// Audience groups (the same groups the dashboard filters use; the server validates them)
export const SKIN_TYPES = ["oily", "combination", "normal", "dry", "sensitive"].map((v) => ({ value: v, label: v[0].toUpperCase() + v.slice(1) }));
export const AGE_BANDS = ["18-24", "25-34", "35-44", "45-54", "55+"].map((v) => ({ value: v, label: v }));
export const REGION_GROUPS = [
  ["india-north", "India: North"], ["india-south", "India: South"], ["india-west", "India: West"], ["india-east", "India: East"],
  ["middle-east", "Middle East"], ["europe", "Europe"], ["americas", "Americas"], ["asia-pacific", "Asia-Pacific"], ["africa", "Africa"],
].map(([value, label]) => ({ value, label }));
