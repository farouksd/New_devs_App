import React, { useEffect, useState } from "react";
import { RevenueSummary } from "./RevenueSummary";
import { useAuth } from "../contexts/AuthContext.new";
import { SecureAPI } from "../lib/secureApi";

const Dashboard: React.FC = () => {
  const { user } = useAuth();
  const tenantId = user?.tenant_id ?? null;
  const [properties, setProperties] = useState<Array<{
    property_id: string;
    name: string;
    timezone: string;
  }>>([]);
  const [selectedProperty, setSelectedProperty] = useState('');
  const [propertiesLoading, setPropertiesLoading] = useState(true);
  const [propertiesError, setPropertiesError] = useState('');

  useEffect(() => {
    let active = true;

    const loadProperties = async () => {
      setPropertiesLoading(true);
      setPropertiesError('');
      setProperties([]);
      setSelectedProperty('');
      try {
        const result = await SecureAPI.getDashboardProperties();
        if (active) {
          setProperties(result);
          setSelectedProperty(result[0]?.property_id ?? '');
        }
      } catch (error) {
        console.error('Failed to load dashboard properties', error);
        if (active) {
          setProperties([]);
          setSelectedProperty('');
          setPropertiesError('Failed to load properties');
        }
      } finally {
        if (active) setPropertiesLoading(false);
      }
    };

    void loadProperties();
    return () => {
      active = false;
    };
  }, [tenantId]);

  return (
    <div className="p-4 lg:p-6 min-h-full">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-2xl font-bold mb-6 text-gray-900">Property Management Dashboard</h1>

        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 lg:p-6">
          <div className="mb-6">
            <div className="flex flex-col sm:flex-row sm:justify-between sm:items-start gap-4">
              <div>
                <h2 className="text-lg lg:text-xl font-medium text-gray-900 mb-2">Revenue Overview</h2>
                <p className="text-sm lg:text-base text-gray-600">
                  Monthly performance insights for your properties
                </p>
              </div>
              
              {/* Property Selector */}
              <div className="flex flex-col sm:items-end">
                <label className="text-xs font-medium text-gray-700 mb-1">Select Property</label>
                <select
                  value={selectedProperty}
                  onChange={(e) => setSelectedProperty(e.target.value)}
                  disabled={propertiesLoading || properties.length === 0}
                  className="block w-full sm:w-auto min-w-[200px] px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm"
                >
                  {properties.map((property) => (
                    <option key={property.property_id} value={property.property_id}>
                      {property.name}
                    </option>
                  ))}
                </select>
                {propertiesError && <p className="text-xs text-red-500 mt-1">{propertiesError}</p>}
              </div>
            </div>
          </div>

          <div className="space-y-6">
            {selectedProperty && <RevenueSummary propertyId={selectedProperty} />}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
