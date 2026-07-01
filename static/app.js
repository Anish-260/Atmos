(function () {
  let currentUnit = 'metric';
  let mapInstance = null;
  let baseLayerInstance = null;
  let weatherOverlayInstance = null;
  let markerInstance = null;
  let latestMapState = null;
  let mapRenderFrame = null;
  let tempChartInstance = null;
  let rainChartInstance = null;
  let latestChartData = null;
  let activeMapLayer = 'clouds_new';
  let requestCounter = 0;
  let lastRenderedRequestNum = 0;
  const ASSET_BUILD_VERSION = '2026-06-30-frontend-v2';
  const DEVELOPMENT_HOSTS = ['localhost', '127.0.0.1'];
  const isDevelopmentHost = DEVELOPMENT_HOSTS.includes(window.location.hostname);

  const form = document.getElementById('weather-form');
  const geoForm = document.getElementById('geo-form');
  const geoButton = document.getElementById('geo-button');
  const button = document.getElementById('search-button');
  const loadingMessage = document.getElementById('loading-message');
  const themeToggle = document.getElementById('theme-toggle');
  const dashboardContent = document.getElementById('dashboard-content');
  const skeletonGrid = document.getElementById('skeleton-grid');
  const chartDataElement = document.getElementById('chart-data');

  function debugLog(message, detail) {
    if (!isDevelopmentHost || !window.console) return;
    if (detail !== undefined) {
      console.info(`[Atmos] ${message}`, detail);
    } else {
      console.info(`[Atmos] ${message}`);
    }
  }

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  function getCsrfToken() {
    const input = document.querySelector('[name=csrfmiddlewaretoken]');
    if (input) return input.value;
    return getCookie('csrftoken') || '';
  }

  function setLoading(isLoading) {
    if (button) {
      button.disabled = isLoading;
      button.classList.toggle('is-loading', isLoading);
    }
    if (loadingMessage) {
      loadingMessage.classList.toggle('is-visible', isLoading);
      if (isLoading) {
        loadingMessage.textContent = 'Fetching weather...';
      }
    }
    document.body.classList.toggle('is-loading', isLoading);
    if (isLoading) {
      if (dashboardContent) dashboardContent.classList.add('hidden');
      if (skeletonGrid) skeletonGrid.classList.remove('hidden');
    }
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('weather-theme', theme);
  }

  function getCoordinatesFromUI() {
    const coordsElem = document.getElementById('detail-coords');
    if (!coordsElem) return null;
    const parts = coordsElem.textContent.split(',');
    if (parts.length !== 2) return null;
    const lat = parseFloat(parts[0].trim());
    const lon = parseFloat(parts[1].trim());
    if (isNaN(lat) || isNaN(lon)) return null;
    return { lat, lon };
  }

  // --- LEAFLET MAP INTEGRATION ---
  function mapHasLayout() {
    const mapContainer = document.getElementById('interactive-map');
    if (!mapContainer) return false;
    if (dashboardContent && dashboardContent.classList.contains('hidden')) return false;
    return mapContainer.offsetWidth > 0 && mapContainer.offsetHeight > 0;
  }

  function scheduleMapUpdate(lat, lon, layerKey, attempt) {
    latestMapState = { lat: lat, lon: lon, layerKey: layerKey };
    if (mapRenderFrame) {
      cancelAnimationFrame(mapRenderFrame);
    }
    mapRenderFrame = requestAnimationFrame(function () {
      mapRenderFrame = null;
      if (!mapHasLayout()) {
        if ((attempt || 0) < 10) {
          scheduleMapUpdate(lat, lon, layerKey, (attempt || 0) + 1);
        }
        return;
      }
      initOrUpdateMap(lat, lon, layerKey);
    });
  }

  function invalidateMapAfterLayout() {
    if (!mapInstance) return;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        if (mapInstance) {
          mapInstance.invalidateSize();
        }
      });
    });
  }

  function initOrUpdateMap(lat, lon, layerKey) {
    const mapContainer = document.getElementById('interactive-map');
    if (!mapContainer || typeof L === 'undefined') return;

    const theme = document.documentElement.dataset.theme || 'light';
    const isDark = theme === 'dark';
    
    const baseMapUrl = isDark 
      ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
      : 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png';

    const baseMapAttribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>';
    const weatherTileUrl = `/map-tile/${layerKey}/{z}/{x}/{y}.png`;

    if (!mapInstance) {
      mapInstance = L.map(mapContainer, {
        zoomControl: true,
        scrollWheelZoom: false
      }).setView([lat, lon], 5);
      debugLog('Map initialized', { lat: lat, lon: lon, layer: layerKey });
      console.log("Map initialized");

      baseLayerInstance = L.tileLayer(baseMapUrl, {
        attribution: baseMapAttribution,
        maxZoom: 19
      }).addTo(mapInstance);

      weatherOverlayInstance = L.tileLayer(weatherTileUrl, {
        opacity: 0.65,
        maxZoom: 19
      }).addTo(mapInstance);
      debugLog('Overlay switched', { layer: layerKey });
      console.log("Overlay changed");

      markerInstance = L.marker([lat, lon]).addTo(mapInstance)
        .bindPopup(`<b>Location Coordinates</b><br>${lat.toFixed(4)}, ${lon.toFixed(4)}`)
        .openPopup();

      updateMapLegend(layerKey);
    } else {
      mapInstance.setView([lat, lon], mapInstance.getZoom());
      console.log("Map updated");
      
      if (baseLayerInstance) {
        baseLayerInstance.setUrl(baseMapUrl);
        if (!mapInstance.hasLayer(baseLayerInstance)) {
          baseLayerInstance.addTo(mapInstance);
        }
      } else {
        baseLayerInstance = L.tileLayer(baseMapUrl, {
          attribution: baseMapAttribution,
          maxZoom: 19
        }).addTo(mapInstance);
      }
      
      setWeatherOverlayWithFade(weatherTileUrl, layerKey);
      
      if (markerInstance) {
        markerInstance.setLatLng([lat, lon])
          .setPopupContent(`<b>Location Coordinates</b><br>${lat.toFixed(4)}, ${lon.toFixed(4)}`);
        if (!mapInstance.hasLayer(markerInstance)) {
          markerInstance.addTo(mapInstance);
        }
      } else {
        markerInstance = L.marker([lat, lon]).addTo(mapInstance)
          .bindPopup(`<b>Location Coordinates</b><br>${lat.toFixed(4)}, ${lon.toFixed(4)}`);
      }
    }

    invalidateMapAfterLayout();
  }

  function setWeatherOverlayWithFade(newUrl, layerKey) {
    if (!mapInstance) return;
    const oldOverlay = weatherOverlayInstance;

    const newOverlay = L.tileLayer(newUrl, {
      opacity: 0,
      maxZoom: 19
    }).addTo(mapInstance);

    let opacity = 0;
    const fadeInterval = setInterval(() => {
      opacity += 0.05;
      if (opacity >= 0.65) {
        newOverlay.setOpacity(0.65);
        clearInterval(fadeInterval);
        if (oldOverlay && mapInstance.hasLayer(oldOverlay)) {
          mapInstance.removeLayer(oldOverlay);
        }
      } else {
        newOverlay.setOpacity(opacity);
        if (oldOverlay) {
          oldOverlay.setOpacity(0.65 - opacity);
        }
      }
    }, 20); // 20ms * 13 steps = ~260ms fade animation!

    weatherOverlayInstance = newOverlay;
    debugLog('Overlay switched', { layer: layerKey });
    console.log("Overlay changed");
    updateMapLegend(layerKey);
  }

  function updateMapLegend(layerKey) {
    const legend = document.getElementById('map-legend');
    if (!legend) return;

    let title = "";
    let gradient = "";
    let ticks = [];

    if (layerKey === 'clouds_new') {
      title = "Cloud Cover";
      gradient = "linear-gradient(to right, rgba(255,255,255,0.1), rgba(255,255,255,0.9))";
      ticks = ["0%", "50%", "100%"];
    } else if (layerKey === 'precipitation_new') {
      title = "Precipitation";
      gradient = "linear-gradient(to right, #e0f2fe, #60a5fa, #2563eb, #4f46e5)";
      ticks = ["0 mm", "5 mm", "15 mm", "50+ mm"];
    } else if (layerKey === 'temp_new') {
      title = "Temperature";
      gradient = "linear-gradient(to right, #4f46e5, #06b6d4, #10b981, #eab308, #ef4444)";
      ticks = ["-40°C", "-20°C", "0°C", "20°C", "40°C"];
      if (currentUnit === 'imperial') {
        ticks = ["-40°F", "-4°F", "32°F", "68°F", "104°F"];
      }
    } else if (layerKey === 'wind_new') {
      title = "Wind Speed";
      gradient = "linear-gradient(to right, #ecfdf5, #a7f3d0, #34d399, #059669, #047857)";
      ticks = ["0 m/s", "10 m/s", "25 m/s", "50 m/s"];
      if (currentUnit === 'imperial') {
        ticks = ["0 mph", "22 mph", "56 mph", "112 mph"];
      }
    } else if (layerKey === 'pressure_new') {
      title = "Pressure";
      gradient = "linear-gradient(to right, #06b6d4, #3b82f6, #6366f1, #a855f7, #ec4899)";
      ticks = ["950 hPa", "975 hPa", "1000 hPa", "1025 hPa", "1050 hPa"];
    }

    legend.innerHTML = `
      <div class="legend-title">${title}</div>
      <div class="legend-bar" style="background: ${gradient};"></div>
      <div class="legend-ticks">
        ${ticks.map(tick => `<span>${tick}</span>`).join('')}
      </div>
    `;
    legend.classList.add('is-visible');
  }

  function switchMapLayer(layerKey) {
    activeMapLayer = layerKey;
    const coords = getCoordinatesFromUI();
    if (coords) {
      scheduleMapUpdate(coords.lat, coords.lon, layerKey);
    }
  }

  function destroyExistingChart(canvas, trackedChart) {
    const registeredChart = typeof Chart.getChart === 'function' ? Chart.getChart(canvas) : null;
    if (trackedChart) {
      trackedChart.destroy();
    }
    if (registeredChart && registeredChart !== trackedChart) {
      registeredChart.destroy();
    }
  }

  function updateCharts(chartData, theme) {
    if (typeof Chart === 'undefined') return;

    const tempCtx = document.getElementById('temperature-chart');
    const rainCtx = document.getElementById('rain-chart');
    if (!tempCtx || !rainCtx) return;

    const isDark = theme === 'dark';
    const gridColor = isDark ? 'rgba(226, 232, 240, 0.08)' : 'rgba(15, 23, 42, 0.06)';
    const textColor = isDark ? '#b7c6cc' : '#52636b';

    // 1. Temperature Trend Chart
    destroyExistingChart(tempCtx, tempChartInstance);
    const tempCtx2d = tempCtx.getContext('2d');
    const tempGradient = tempCtx2d.createLinearGradient(0, 0, 0, 220);
    tempGradient.addColorStop(0, isDark ? 'rgba(94, 234, 212, 0.24)' : 'rgba(15, 118, 110, 0.2)');
    tempGradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

    tempChartInstance = new Chart(tempCtx, {
      type: 'line',
      data: {
        labels: chartData.hourly_labels,
        datasets: [{
          label: 'Temperature',
          data: chartData.hourly_temperatures,
          borderColor: isDark ? '#5eead4' : '#0f766e',
          borderWidth: 3,
          backgroundColor: tempGradient,
          fill: true,
          tension: 0.4,
          pointBackgroundColor: isDark ? '#fbbf24' : '#b45309',
          pointBorderColor: 'transparent',
          pointRadius: 4,
          pointHoverRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            padding: 10,
            backgroundColor: isDark ? '#0f172a' : '#ffffff',
            titleColor: isDark ? '#f8fafc' : '#0f172a',
            bodyColor: isDark ? '#cbd5e1' : '#334155',
            borderColor: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.1)',
            borderWidth: 1,
            displayColors: false,
            callbacks: {
              label: function(context) {
                return `Temperature: ${context.parsed.y}°`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: textColor, font: { family: 'Poppins', size: 10 } }
          },
          y: {
            grid: { color: gridColor },
            ticks: { color: textColor, font: { family: 'Poppins', size: 10 } }
          }
        }
      }
    });

    // 2. Rain Probability Chart
    destroyExistingChart(rainCtx, rainChartInstance);
    const rainCtx2d = rainCtx.getContext('2d');
    const rainGradient = rainCtx2d.createLinearGradient(0, 0, 0, 220);
    rainGradient.addColorStop(0, isDark ? 'rgba(96, 165, 250, 0.35)' : 'rgba(37, 99, 235, 0.25)');
    rainGradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

    rainChartInstance = new Chart(rainCtx, {
      type: 'line',
      data: {
        labels: chartData.hourly_labels,
        datasets: [{
          label: 'Rain Probability',
          data: chartData.hourly_rain,
          borderColor: isDark ? '#60a5fa' : '#2563eb',
          borderWidth: 3,
          backgroundColor: rainGradient,
          fill: true,
          tension: 0.4,
          pointBackgroundColor: isDark ? '#60a5fa' : '#2563eb',
          pointBorderColor: 'transparent',
          pointRadius: 4,
          pointHoverRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            padding: 10,
            backgroundColor: isDark ? '#0f172a' : '#ffffff',
            titleColor: isDark ? '#f8fafc' : '#0f172a',
            bodyColor: isDark ? '#cbd5e1' : '#334155',
            borderColor: isDark ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.1)',
            borderWidth: 1,
            displayColors: false,
            callbacks: {
              label: function(context) {
                return `Rain Probability: ${context.parsed.y}%`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: textColor, font: { family: 'Poppins', size: 10 } }
          },
          y: {
            grid: { color: gridColor },
            min: 0,
            max: 100,
            ticks: { 
              color: textColor, 
              font: { family: 'Poppins', size: 10 },
              stepSize: 25,
              callback: function(value) { return value + '%'; }
            }
          }
        }
      }
    });
  }

  function generateAIInsights(data) {
    const tempC = currentUnit === 'metric' ? parseFloat(data.weather.temperature) : (parseFloat(data.weather.temperature) - 32) * 5/9;
    const feelsLikeC = currentUnit === 'metric' ? parseFloat(data.weather.feels_like) : (parseFloat(data.weather.feels_like) - 32) * 5/9;
    const humidityVal = parseFloat(data.weather.humidity) || 50;
    const windSpeedVal = parseFloat(data.weather.wind_speed) || 0;
    const rainProbVal = data.environmental && data.environmental.rain_probability !== undefined ? data.environmental.rain_probability : 0;
    const uvVal = data.environmental && data.environmental.uv_index !== undefined ? parseFloat(data.environmental.uv_index) : 0;
    const aqiVal = data.air_quality && data.air_quality.aqi !== undefined ? parseInt(data.air_quality.aqi) : 1;
    const aqiLabelVal = data.air_quality && data.air_quality.label ? data.air_quality.label : 'Good';
    const sunriseVal = data.weather && data.weather.sunrise ? data.weather.sunrise : '--';
    const sunsetVal = data.weather && data.weather.sunset ? data.weather.sunset : '--';

    // Calculate Comfort Score (0-100)
    let comfort = 100;
    if (humidityVal > 60) comfort -= (humidityVal - 60) * 0.5;
    if (humidityVal < 30) comfort -= (30 - humidityVal) * 0.2;
    if (tempC > 30) comfort -= (tempC - 30) * 3;
    if (tempC < 15) comfort -= (15 - tempC) * 2;
    if (windSpeedVal > 25) comfort -= (windSpeedVal - 25) * 0.5;
    comfort -= rainProbVal * 0.4;
    comfort -= (aqiVal - 1) * 8;
    comfort = Math.max(0, Math.min(100, Math.round(comfort)));

    // Calculate Weather Score (0-100)
    let weatherScore = 100;
    weatherScore -= rainProbVal * 0.45;
    weatherScore -= (aqiVal - 1) * 10;
    if (uvVal > 7) weatherScore -= (uvVal - 7) * 4;
    if (windSpeedVal > 20) weatherScore -= (windSpeedVal - 20) * 0.4;
    if (tempC > 28) weatherScore -= (tempC - 28) * 2.5;
    if (tempC < 17) weatherScore -= (17 - tempC) * 1.5;
    weatherScore = Math.max(0, Math.min(100, Math.round(weatherScore)));

    // Update Score Elements
    const weatherScoreElem = document.getElementById('ai-weather-score');
    const comfortScoreElem = document.getElementById('ai-comfort-score');
    if (weatherScoreElem) weatherScoreElem.textContent = `${weatherScore}/100`;
    if (comfortScoreElem) comfortScoreElem.textContent = `${comfort}/100`;

    // Generate Paragraph Recommendations
    const city = data.weather.city;
    const desc = data.weather.description.toLowerCase();
    const tempText = `${data.weather.temperature}\u00B0${data.weather.temperature_unit}`;
    const feelsText = `${data.weather.feels_like}\u00B0${data.weather.temperature_unit}`;

    // 1. Summary
    const summary = `Atmos AI reports that ${city} is experiencing ${desc} weather with a temperature of ${tempText}, which feels like ${feelsText}. Humidity is standing at ${humidityVal}% with winds around ${windSpeedVal} ${data.weather.wind_unit}. Local sunrise is recorded at ${sunriseVal} followed by sunset at ${sunsetVal}.`;
    
    // 2. Travel Advice
    let travel = "Ideal transit conditions observed with clear sightlines. Standard travel schedules apply.";
    if (rainProbVal > 50) {
      travel = `Adverse wet road conditions expected due to a high ${rainProbVal}% rain probability. Slow down and expect slight traffic delays.`;
    } else if (parseFloat(data.weather.visibility) < 5) {
      travel = `Visibility is currently reduced to ${data.weather.visibility} km. Drive with extra safety precautions and low-beam headlights.`;
    }

    // 3. Clothing Recommendation
    let clothing = "Mild weather conditions. Standard clothing like t-shirts, light pants, or shorts are recommended.";
    if (tempC < 12) {
      clothing = "Cold environment. Dress in warm thermal layers, heavy coats, sweaters, and closed shoes to maintain body heat.";
    } else if (tempC < 20) {
      clothing = "Cool temperatures. A fleece jacket, sweatshirt, or light sweater over a shirt is advised.";
    } else if (tempC >= 28) {
      clothing = "Warm temperature alert. Wear loose, light-colored, breathable fabrics. Bring a hat and sunglasses for sun protection.";
    }

    // 4. Outdoor Activity Recommendation
    let outdoor = "Great conditions for outdoor walks, jogs, hiking, or yard work. Enjoy the fresh atmosphere!";
    if (rainProbVal > 40) {
      outdoor = "High precipitation chance makes outdoor workouts unsuitable. Consider indoor recreation or gym routines today.";
    } else if (tempC > 33 || feelsLikeC > 35) {
      outdoor = "Severe thermal stress. Avoid strenuous exercises outdoors during peak afternoon hours to prevent heat strain.";
    } else if (tempC < 8) {
      outdoor = "Chilly air. Ensure deep muscular warmups and layered activewear if executing outdoor workouts.";
    }

    // 5. Rain Warning
    let rainWarning = "No precipitation is indicated on current scans. Dry conditions prevail.";
    if (rainProbVal > 70) {
      rainWarning = `CRITICAL ALERT: High probability of downpours (${rainProbVal}%). A heavy raincoat or umbrella is highly necessary.`;
    } else if (rainProbVal > 30) {
      rainWarning = `ALERT: Passing showers are likely (${rainProbVal}% chance). Keep a compact umbrella handy.`;
    }

    // 6. UV Warning
    let uvWarning = "Low UV radiation. No special sun protective measures are required.";
    if (uvVal >= 8) {
      uvWarning = `CRITICAL WARNING: Very high UV index (${uvVal}). Sunburn can occur in under 15 minutes. Apply SPF 30+, wear a hat, and limit direct exposure.`;
    } else if (uvVal >= 3) {
      uvWarning = `WARNING: Moderate UV index (${uvVal}). Sunscreen is recommended for prolonged outdoor intervals.`;
    }

    // 7. Air Quality Advice
    let aqiAdvice = `Healthy atmosphere indexes (${aqiVal} - ${aqiLabelVal}). Healthy conditions for outdoor breathing.`;
    if (aqiVal >= 4) {
      aqiAdvice = `WARNING: Poor air quality (${aqiVal} - ${aqiLabelVal}). Sensitive individuals should limit outdoor activities and wear filters.`;
    } else if (aqiVal === 3) {
      aqiAdvice = `ALERT: Moderate pollution levels (${aqiVal} - ${aqiLabelVal}). General public should monitor for lung/throat irritation.`;
    }

    // 8. Hydration Advice
    let hydration = "Maintain normal daily fluid intake of 1.5 to 2 liters of water to support physiological balance.";
    if (tempC > 28 || humidityVal < 30) {
      hydration = "Accelerated sweat losses expected. Drink at least 2.5 to 3 liters of water to avoid heat dehydration.";
    } else if (tempC < 10) {
      hydration = "Cold temperatures reduce active thirst triggers. Stay mindful and consume warm fluids periodically.";
    }

    const aiList = [
      `<li><strong>AI Summary:</strong> ${summary}</li>`,
      `<li><strong>Travel Advice:</strong> ${travel}</li>`,
      `<li><strong>Clothing Details:</strong> ${clothing}</li>`,
      `<li><strong>Outdoor Activities:</strong> ${outdoor}</li>`,
      `<li><strong>Rain Warning:</strong> ${rainWarning}</li>`,
      `<li><strong>UV Advisory:</strong> ${uvWarning}</li>`,
      `<li><strong>Air Quality:</strong> ${aqiAdvice}</li>`,
      `<li><strong>Hydration Level:</strong> ${hydration}</li>`
    ];

    const listElement = document.getElementById('insight-list');
    if (listElement) {
      listElement.innerHTML = aiList.join('');
    }
  }

  function initAIInsightsFromDOM() {
    const tempElem = document.getElementById('weather-temp');
    if (!tempElem) return;

    const weather = {
      temperature: tempElem.childNodes[0] ? tempElem.childNodes[0].textContent.trim() : '0',
      temperature_unit: tempElem.querySelector('span') ? tempElem.querySelector('span').textContent.replace('°', '').trim() : 'C',
      feels_like: document.getElementById('detail-feels-like') ? document.getElementById('detail-feels-like').textContent.replace('°', '').replace('C', '').replace('F', '').trim() : '0',
      humidity: document.getElementById('detail-humidity') ? document.getElementById('detail-humidity').textContent.replace('%', '').trim() : '50',
      wind_speed: document.getElementById('detail-wind') ? parseFloat(document.getElementById('detail-wind').textContent) : '0',
      wind_unit: document.getElementById('detail-wind') ? document.getElementById('detail-wind').textContent.replace(/[0-9.]/g, '').trim() : 'km/h',
      visibility: document.getElementById('detail-visibility') ? document.getElementById('detail-visibility').textContent.replace('km', '').trim() : '10',
      sunrise: document.getElementById('detail-sunrise') ? document.getElementById('detail-sunrise').textContent.trim() : '--',
      sunset: document.getElementById('detail-sunset') ? document.getElementById('detail-sunset').textContent.trim() : '--',
      city: document.getElementById('weather-city') ? document.getElementById('weather-city').textContent.trim() : 'City',
      description: document.getElementById('weather-description') ? document.getElementById('weather-description').textContent.trim() : 'Clear'
    };

    const environmental = {
      rain_probability: document.getElementById('insight-rain') ? parseInt(document.getElementById('insight-rain').textContent) : 0,
      uv_index: document.getElementById('insight-uv') ? parseFloat(document.getElementById('insight-uv').textContent) : 0
    };

    const air_quality = {
      aqi: document.getElementById('insight-aqi') ? parseInt(document.getElementById('insight-aqi').textContent) : 1,
      label: document.getElementById('insight-aqi-label') ? document.getElementById('insight-aqi-label').textContent.trim() : 'Good'
    };

    const mockData = { weather, environmental, air_quality };
    generateAIInsights(mockData);
  }



  function updateLocalClock() {
    const clock = document.getElementById('detail-local-time');
    if (!clock) return;
    const offsetSeconds = parseInt(clock.getAttribute('data-timezone-offset'));
    if (isNaN(offsetSeconds)) {
      clock.textContent = '--:--';
      return;
    }
    const now = new Date();
    const utc = now.getTime() + (now.getTimezoneOffset() * 60000);
    const cityTime = new Date(utc + (offsetSeconds * 1000));
    clock.textContent = cityTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true });
  }

  function updateUIElements(data) {
    if (!data.weather) return;

    currentUnit = data.unit;

    document.body.style.backgroundImage = `url('${data.image_url}')`;

    const cityInput = document.getElementById('city-input');
    if (cityInput) cityInput.value = data.city_input;

    const favCityInput = document.getElementById('fav-city-input');
    if (favCityInput) favCityInput.value = data.city_input;

    document.getElementById('weather-description').textContent = data.weather.description;
    document.getElementById('weather-city').textContent = data.weather.city;
    document.getElementById('weather-country-date').textContent = `${data.weather.country} \u00B7 ${data.weather.date}`;

    const tempElem = document.getElementById('weather-temp');
    if (tempElem) {
      tempElem.innerHTML = `${data.weather.temperature}<span>&deg;${data.weather.temperature_unit}</span>`;
    }
    const heroFeelsLike = document.getElementById('weather-feels-like');
    if (heroFeelsLike) {
      const feelsLikeValue = heroFeelsLike.querySelector('strong');
      const feelsLikeText = `${data.weather.feels_like}\u00B0${data.weather.temperature_unit}`;
      if (feelsLikeValue) {
        feelsLikeValue.textContent = feelsLikeText;
      } else {
        heroFeelsLike.textContent = `Feels like ${feelsLikeText}`;
      }
    }

    const heroHighLow = document.getElementById('weather-high-low');
    if (heroHighLow) {
      const highLowValue = heroHighLow.querySelector('strong');
      const todayForecast = data.daily_forecast && data.daily_forecast[0];
      const highLowText = todayForecast
        ? `${todayForecast.high}\u00B0 / ${todayForecast.low}\u00B0${todayForecast.temperature_unit}`
        : '--';
      if (highLowValue) {
        highLowValue.textContent = highLowText;
      } else {
        heroHighLow.textContent = `High / Low ${highLowText}`;
      }
    }

    const iconAnim = document.getElementById('weather-icon-anim');
    if (iconAnim) {
      iconAnim.className = data.weather.animated_icon_class;
    }
    const iconImg = document.getElementById('weather-icon-img');
    if (iconImg) {
      iconImg.src = data.weather.icon_url;
      iconImg.alt = data.weather.description;
    }

    const favButton = document.getElementById('favorite-toggle-btn');
    if (favButton) {
      favButton.textContent = data.is_favourite ? '❤️ Saved' : '♡ Save Favourite';
    }

    document.getElementById('insight-rain').textContent = `${data.environmental.rain_probability}%`;
    document.getElementById('insight-uv').textContent = data.environmental.uv_index;
    document.getElementById('insight-uv-label').textContent = data.environmental.uv_label;
    document.getElementById('insight-aqi').textContent = data.air_quality.aqi;
    document.getElementById('insight-aqi-label').textContent = data.air_quality.label;

    const detailFeelsLike = document.getElementById('detail-feels-like');
    if (detailFeelsLike) {
      detailFeelsLike.textContent = `${data.weather.feels_like}\u00B0${data.weather.temperature_unit}`;
    }
    document.getElementById('detail-humidity').textContent = `${data.weather.humidity}%`;
    document.getElementById('detail-pressure').textContent = `${data.weather.pressure} hPa`;
    document.getElementById('detail-wind').textContent = `${data.weather.wind_speed} ${data.weather.wind_unit}`;
    document.getElementById('detail-visibility').textContent = `${data.weather.visibility} km`;
    document.getElementById('detail-sunrise').textContent = data.weather.sunrise;
    document.getElementById('detail-sunset').textContent = data.weather.sunset;
    const detailUv = document.getElementById('detail-uv');
    if (detailUv) {
      detailUv.innerHTML = `${data.environmental.uv_index} <span class="sub-label">(${data.environmental.uv_label})</span>`;
    }
    const detailAqi = document.getElementById('detail-aqi');
    if (detailAqi) {
      detailAqi.innerHTML = `${data.air_quality.aqi} <span class="sub-label">(${data.air_quality.label})</span>`;
    }
    const detailCountry = document.getElementById('detail-country');
    if (detailCountry) {
      detailCountry.textContent = data.weather.country;
    }
    document.getElementById('detail-coords').textContent = `${data.weather.latitude}, ${data.weather.longitude}`;
    document.getElementById('detail-aqi-advice').textContent = data.air_quality.advice;

    const localTimeElem = document.getElementById('detail-local-time');
    if (localTimeElem) {
      localTimeElem.setAttribute('data-timezone-offset', data.weather.timezone_offset);
      updateLocalClock();
    }

    const rail = document.getElementById('hourly-forecast-rail');
    if (rail && data.hourly_forecast) {
      rail.innerHTML = data.hourly_forecast.map(hour => `
        <article class="forecast-card">
          <span>${hour.time}</span>
          <span class="${hour.animated_icon_class}" aria-hidden="true"></span>
          <img src="${hour.icon_url}" alt="${hour.description}" loading="lazy">
          <strong>${hour.temperature}&deg;${hour.temperature_unit}</strong>
          <small>${hour.rain_probability}% rain</small>
        </article>
      `).join('');
    }

    const grid = document.getElementById('daily-forecast-grid');
    if (grid && data.daily_forecast) {
      grid.innerHTML = data.daily_forecast.map(day => `
        <article class="daily-card">
          <div>
            <strong>${day.label}</strong>
            <span>${day.date}</span>
          </div>
          <img src="${day.icon_url}" alt="${day.description}" loading="lazy">
          <div>
            <strong>${day.high}&deg;/${day.low}&deg;${day.temperature_unit}</strong>
            <span>${day.rain_probability}% rain &middot; ${day.humidity}% humidity</span>
          </div>
        </article>
      `).join('');
    }

    const mapCoordsLabel = document.getElementById('map-coordinates-label');
    if (mapCoordsLabel) {
      mapCoordsLabel.textContent = `${data.weather.latitude}, ${data.weather.longitude}`;
    }

    const csrfToken = getCsrfToken();
    updateChipRow('favorites-chip-row', data.favourite_cities, csrfToken, data.unit);
    updateChipRow('recent-chip-row', data.recent_searches, csrfToken, data.unit);

    const unitButtons = document.querySelectorAll('.segmented button');
    unitButtons.forEach(btn => {
      btn.classList.toggle('active', btn.value === data.unit);
    });

    // Update Hero card Humidity and Wind
    const heroHumidity = document.getElementById('weather-humidity');
    if (heroHumidity) {
      const humVal = heroHumidity.querySelector('strong');
      if (humVal) humVal.textContent = `${data.weather.humidity}%`;
    }
    const heroWind = document.getElementById('weather-wind');
    if (heroWind) {
      const windVal = heroWind.querySelector('strong');
      if (windVal) windVal.textContent = `${data.weather.wind_speed} ${data.weather.wind_unit}`;
    }

    // Update Today's Highlights card
    const highlightHigh = document.getElementById('highlight-high');
    const highlightLow = document.getElementById('highlight-low');
    const highlightFeelsLike = document.getElementById('highlight-feels-like');
    const highlightHumidity = document.getElementById('highlight-humidity');
    const highlightWind = document.getElementById('highlight-wind');
    const highlightVisibility = document.getElementById('highlight-visibility');

    const todayForecast = data.daily_forecast && data.daily_forecast[0];
    if (highlightHigh) highlightHigh.textContent = todayForecast ? `${todayForecast.high}\u00B0${todayForecast.temperature_unit}` : '--';
    if (highlightLow) highlightLow.textContent = todayForecast ? `${todayForecast.low}\u00B0${todayForecast.temperature_unit}` : '--';
    if (highlightFeelsLike) highlightFeelsLike.textContent = `${data.weather.feels_like}\u00B0${data.weather.temperature_unit}`;
    if (highlightHumidity) highlightHumidity.textContent = `${data.weather.humidity}%`;
    if (highlightWind) highlightWind.textContent = `${data.weather.wind_speed} ${data.weather.wind_unit}`;
    if (highlightVisibility) highlightVisibility.textContent = `${data.weather.visibility} km`;

    // Render Atmos AI assistant insights
    generateAIInsights(data);

    latestChartData = data.charts;
    const activeTheme = document.documentElement.dataset.theme || 'light';
    updateCharts(latestChartData, activeTheme);

    scheduleMapUpdate(parseFloat(data.weather.latitude), parseFloat(data.weather.longitude), activeMapLayer);
  }

  function updateChipRow(containerId, list, csrfToken, unit) {
    const row = document.querySelector(`#${containerId}`);
    if (!row) return;
    
    const wrapper = row.closest('div');
    const chipContainer = wrapper.querySelector('.chip-row');
    if (!chipContainer) return;

    if (!list || !list.length) {
      chipContainer.innerHTML = `<span class="empty-chip">${containerId.includes('favorites') ? 'No favourites yet' : 'Searches appear here'}</span>`;
      return;
    }

    chipContainer.innerHTML = list.map(city => `
      <form method="POST" class="chip-form">
        <input type="hidden" name="csrfmiddlewaretoken" value="${csrfToken}">
        <input type="hidden" name="selected_city" value="${city}">
        <input type="hidden" name="unit" value="${unit}">
        <button class="chip" type="submit">${city}</button>
      </form>
    `).join('');
  }

  function fetchWeatherData(params) {
    requestCounter++;
    const currentRequestNum = requestCounter;
    console.log(`Search request started. Request number: ${currentRequestNum}`);

    setLoading(true);

    const prevError = document.querySelector('.control-panel .message.error');
    if (prevError) prevError.remove();

    const queryParams = new URLSearchParams();
    for (const key in params) {
      if (params[key] !== undefined && params[key] !== null) {
        queryParams.append(key, params[key]);
      }
    }
    queryParams.append('format', 'json');

    fetch('/?' + queryParams.toString(), {
      headers: {
        'X-Requested-With': 'XMLHttpRequest'
      }
    })
      .then(response => {
        console.log(`Search response received. Request number: ${currentRequestNum}`);
        if (!response.ok) {
          throw new Error('Weather service unavailable.');
        }
        return response.json();
      })
      .then(data => {
        setLoading(false);
        if (currentRequestNum < lastRenderedRequestNum) {
          console.log(`Search response ignored. Request number: ${currentRequestNum}`);
        } else {
          console.log(`Search response rendered. Request number: ${currentRequestNum}`);
          lastRenderedRequestNum = currentRequestNum;
        }

        if (data.error_message) {
          showFlashMessage(data.error_message, 'error');
          if (skeletonGrid) skeletonGrid.classList.add('hidden');
          if (dashboardContent) dashboardContent.classList.remove('hidden');
        } else {
          updateUIElements(data);
          if (skeletonGrid) skeletonGrid.classList.add('hidden');
          if (dashboardContent) dashboardContent.classList.remove('hidden');

          const newUrl = `/?city=${encodeURIComponent(data.city_input)}&unit=${data.unit}`;
          window.history.pushState({ city: data.city_input, unit: data.unit }, '', newUrl);
          document.title = `Atmos - ${data.weather.city}, ${data.weather.country}`;
        }
      })
      .catch(err => {
        setLoading(false);
        if (currentRequestNum < lastRenderedRequestNum) {
          console.log(`Search response ignored. Request number: ${currentRequestNum}`);
          return;
        }
        showFlashMessage(err.message || 'Check your internet connection.', 'error');
        if (skeletonGrid) skeletonGrid.classList.add('hidden');
        if (dashboardContent) dashboardContent.classList.remove('hidden');
      });
  }

  function toggleFavouriteAjax(formElement) {
    const formData = new FormData(formElement);
    const btn = formElement.querySelector('#favorite-toggle-btn');
    if (btn) {
      formData.append('button_text', btn.textContent.trim());
      btn.disabled = true;
    }
    
    fetch('/', {
      method: 'POST',
      body: formData,
      headers: {
        'X-Requested-With': 'XMLHttpRequest'
      }
    })
      .then(response => {
        if (btn) btn.disabled = false;
        if (!response.ok) throw new Error();
        return response.json();
      })
      .then(data => {
        if (!data.error_message) {
          const favButton = document.getElementById('favorite-toggle-btn');
          if (favButton) {
            favButton.textContent = data.is_favourite ? '❤️ Saved' : '♡ Save Favourite';
          }
          const csrfToken = getCsrfToken();
          updateChipRow('favorites-chip-row', data.favourite_cities, csrfToken, data.unit);
          
          if (data.show_alert && data.alert_message) {
            showFlashMessage(data.alert_message, data.alert_type || 'info');
          }
        } else {
          showFlashMessage(data.error_message, 'error');
        }
      })
      .catch(() => {
        if (btn) btn.disabled = false;
        showFlashMessage('Network connection failed.', 'error');
      });
  }

  function showFlashMessage(message, type = 'error') {
    const controlPanel = document.querySelector('.control-panel');
    if (!controlPanel) return;

    const oldMsgs = controlPanel.querySelectorAll('.message');
    oldMsgs.forEach(el => el.remove());

    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${type}`;
    msgDiv.role = 'alert';
    msgDiv.textContent = message;

    const savedCitiesDiv = controlPanel.querySelector('.saved-cities');
    if (savedCitiesDiv) {
      controlPanel.insertBefore(msgDiv, savedCitiesDiv);
    } else {
      controlPanel.appendChild(msgDiv);
    }
  }

  const savedTheme = localStorage.getItem('weather-theme') || 'light';
  applyTheme(savedTheme);

  document.addEventListener('submit', function (e) {
    const formEl = e.target;
    
    if (formEl.id === 'weather-form') {
      e.preventDefault();
      const city = document.getElementById('city-input').value.trim();
      if (!city) {
        showFlashMessage('Please enter a city name.', 'error');
        return;
      }
      fetchWeatherData({ city: city, unit: currentUnit });
    }
    else if (formEl.classList.contains('chip-form')) {
      e.preventDefault();
      const selected = formEl.querySelector('[name="selected_city"]').value;
      fetchWeatherData({ city: selected, unit: currentUnit });
    }
    else if (formEl.id === 'favorite-toggle-form') {
      e.preventDefault();
      toggleFavouriteAjax(formEl);
    }
  });

  const unitForm = document.querySelector('.segmented');
  if (unitForm) {
    unitForm.addEventListener('click', function (e) {
      const btn = e.target.closest('button');
      if (!btn) return;
      
      e.preventDefault();
      const unit = btn.value;
      const currentCity = document.getElementById('city-input').value.trim();
      
      fetchWeatherData({ city: currentCity, unit: unit });
    });
  }

  document.addEventListener('click', function (e) {
    const mapTab = e.target.closest('.map-tab');
    if (mapTab) {
      e.preventDefault();
      document.querySelectorAll('.map-tab').forEach(t => {
        t.classList.remove('active');
        t.setAttribute('aria-selected', 'false');
      });
      mapTab.classList.add('active');
      mapTab.setAttribute('aria-selected', 'true');
      switchMapLayer(mapTab.dataset.layer);
    }
  });

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      const nextTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
      applyTheme(nextTheme);
      
      const activeTheme = document.documentElement.dataset.theme || 'light';
      
      const coords = getCoordinatesFromUI();
      if (coords) {
        scheduleMapUpdate(coords.lat, coords.lon, activeMapLayer);
      }
      
      if (latestChartData) {
        updateCharts(latestChartData, activeTheme);
      }
    });
  }

  const fullscreenBtn = document.getElementById('map-fullscreen-btn');
  if (fullscreenBtn) {
    fullscreenBtn.addEventListener('click', function (e) {
      e.preventDefault();
      const mapWidget = document.querySelector('.map-widget');
      if (mapWidget) {
        mapWidget.classList.toggle('fullscreen');
        const isFullscreen = mapWidget.classList.contains('fullscreen');
        fullscreenBtn.innerHTML = isFullscreen ? 'Collapse Map' : '⛶ Fullscreen';
        
        setTimeout(() => {
          if (mapInstance) {
            mapInstance.invalidateSize();
          }
        }, 300);
      }
    });
  }

  if (geoButton && geoForm) {
    geoButton.addEventListener('click', function (e) {
      e.preventDefault();
      
      if (!navigator.geolocation) {
        showFlashMessage('Geolocation is not supported by this browser.', 'error');
        return;
      }

      setLoading(true);
      navigator.geolocation.getCurrentPosition(
        function (position) {
          const lat = position.coords.latitude;
          const lon = position.coords.longitude;
          fetchWeatherData({ action: 'geolocation', latitude: lat, longitude: lon, unit: currentUnit });
        },
        function () {
          setLoading(false);
          showFlashMessage('Location unavailable. Please search by city name.', 'error');
        },
        { enableHighAccuracy: false, timeout: 8000, maximumAge: 600000 }
      );
    });
  }

  // --- City Autocomplete Logic ---
  const cityInput = document.getElementById('city-input');
  const autocompleteList = document.getElementById('autocomplete-list');
  
  if (cityInput && autocompleteList) {
    let debounceTimer = null;
    let abortController = null;
    let lastQuery = '';
    const queryCache = {};
    let highlightedIndex = -1;

    function getItems() {
      return autocompleteList.querySelectorAll('.autocomplete-item');
    }

    function highlightItem(index) {
      const items = getItems();
      items.forEach((item, idx) => {
        if (idx === index) {
          item.classList.add('highlighted');
          item.setAttribute('aria-selected', 'true');
          cityInput.setAttribute('aria-activedescendant', item.id);
          item.scrollIntoView({ block: 'nearest' });
        } else {
          item.classList.remove('highlighted');
          item.setAttribute('aria-selected', 'false');
        }
      });
      highlightedIndex = index;
    }

    function selectItem(item) {
      const searchValue = item.getAttribute('data-search-value');
      if (searchValue) {
        cityInput.value = searchValue;
        hideDropdown();
        fetchWeatherData({ city: searchValue, unit: currentUnit });
      }
    }

    function showDropdown() {
      autocompleteList.classList.add('show');
      autocompleteList.setAttribute('aria-expanded', 'true');
    }

    function hideDropdown() {
      autocompleteList.classList.remove('show');
      autocompleteList.setAttribute('aria-expanded', 'false');
      cityInput.removeAttribute('aria-activedescendant');
      highlightedIndex = -1;
    }

    function renderSuggestions(suggestions) {
      autocompleteList.innerHTML = '';
      if (!suggestions || suggestions.length === 0) {
        const li = document.createElement('li');
        li.className = 'autocomplete-message';
        li.textContent = 'No cities found.';
        autocompleteList.appendChild(li);
        showDropdown();
        return;
      }

      suggestions.forEach((item, index) => {
        const li = document.createElement('li');
        li.className = 'autocomplete-item';
        li.setAttribute('role', 'option');
        li.setAttribute('id', `autocomplete-opt-${index}`);
        li.setAttribute('data-search-value', item.search_name);
        
        li.innerHTML = `
          <span class="pin-icon" aria-hidden="true">📍</span>
          <div class="suggestion-details">
            <span class="suggestion-city">${item.city}</span>
            <span class="suggestion-region">${item.region}</span>
          </div>
        `;
        
        li.addEventListener('click', function () {
          selectItem(li);
        });

        li.addEventListener('touchstart', function () {
          selectItem(li);
        }, { passive: true });

        autocompleteList.appendChild(li);
      });

      highlightedIndex = -1;
      showDropdown();
    }

    function fetchSuggestions(query) {
      const trimmedQuery = query.trim();
      
      if (trimmedQuery.length < 1) {
        hideDropdown();
        return;
      }

      if (trimmedQuery === lastQuery) {
        return;
      }
      lastQuery = trimmedQuery;

      if (abortController) {
        abortController.abort();
      }

      if (queryCache[trimmedQuery]) {
        renderSuggestions(queryCache[trimmedQuery]);
        return;
      }

      abortController = new AbortController();
      const signal = abortController.signal;

      fetch(`/autocomplete/?q=${encodeURIComponent(trimmedQuery)}`, { signal })
        .then(response => {
          if (!response.ok) {
            throw new Error('API failed');
          }
          return response.json();
        })
        .then(data => {
          if (data.error) {
            renderError(data.error);
          } else {
            queryCache[trimmedQuery] = data;
            renderSuggestions(data);
          }
        })
        .catch(err => {
          if (err.name === 'AbortError') {
            return;
          }
          renderError('Unable to fetch suggestions.');
        });
    }

    function renderError(message) {
      autocompleteList.innerHTML = '';
      const li = document.createElement('li');
      li.className = 'autocomplete-message';
      li.textContent = message;
      autocompleteList.appendChild(li);
      showDropdown();
    }

    cityInput.addEventListener('input', function () {
      const val = cityInput.value;
      if (debounceTimer) {
        clearTimeout(debounceTimer);
      }
      debounceTimer = setTimeout(() => {
        fetchSuggestions(val);
      }, 250);
    });

    cityInput.addEventListener('keydown', function (e) {
      const items = getItems();
      if (!autocompleteList.classList.contains('show') || items.length === 0) {
        if (e.key === 'ArrowDown' && cityInput.value.trim().length >= 1) {
          fetchSuggestions(cityInput.value);
        }
        return;
      }

      switch (e.key) {
        case 'ArrowDown':
          e.preventDefault();
          let nextIdx = highlightedIndex + 1;
          if (nextIdx >= items.length) {
            nextIdx = 0;
          }
          highlightItem(nextIdx);
          break;

        case 'ArrowUp':
          e.preventDefault();
          let prevIdx = highlightedIndex - 1;
          if (prevIdx < 0) {
            prevIdx = items.length - 1;
          }
          highlightItem(prevIdx);
          break;

        case 'Enter':
          if (highlightedIndex >= 0 && highlightedIndex < items.length) {
            e.preventDefault();
            selectItem(items[highlightedIndex]);
          }
          break;

        case 'Tab':
          if (items.length > 0 && !items[0].classList.contains('autocomplete-message')) {
            e.preventDefault();
            const idx = highlightedIndex >= 0 ? highlightedIndex : 0;
            selectItem(items[idx]);
          }
          break;

        case 'Escape':
          e.preventDefault();
          hideDropdown();
          break;
      }
    });

    document.addEventListener('click', function (e) {
      if (e.target !== cityInput && !autocompleteList.contains(e.target)) {
        hideDropdown();
      }
    });

    cityInput.addEventListener('focus', function () {
      if (cityInput.value.trim().length >= 1) {
        const items = getItems();
        if (items.length > 0) {
          showDropdown();
        } else {
          fetchSuggestions(cityInput.value);
        }
      }
    });

    cityInput.setAttribute('role', 'combobox');
    cityInput.setAttribute('aria-autocomplete', 'list');
    cityInput.setAttribute('aria-expanded', 'false');
    cityInput.setAttribute('aria-owns', 'autocomplete-list');
  }

  window.addEventListener('popstate', function (e) {
    if (e.state && e.state.city) {
      fetchWeatherData({ city: e.state.city, unit: e.state.unit });
    }
  });

  const coords = getCoordinatesFromUI();
  if (coords) {
    scheduleMapUpdate(coords.lat, coords.lon, activeMapLayer);
  }
  if (chartDataElement) {
    latestChartData = JSON.parse(chartDataElement.textContent || '{}');
    const activeTheme = document.documentElement.dataset.theme || 'light';
    if (latestChartData.hourly_labels && latestChartData.hourly_labels.length) {
      updateCharts(latestChartData, activeTheme);
    }
  }
  initAIInsightsFromDOM();

  // Initialize dynamic local time clock
  setInterval(updateLocalClock, 1000);
  updateLocalClock();

  window.addEventListener('load', function () {
    debugLog('Assets loaded', { version: ASSET_BUILD_VERSION });

    if (!('serviceWorker' in navigator)) return;
    if (isDevelopmentHost) {
      debugLog('Service Worker registration skipped in development');
      return;
    }

    navigator.serviceWorker
      .register(`/service-worker.js?v=${ASSET_BUILD_VERSION}`)
      .then(function () {
        debugLog('Service Worker registered', { version: ASSET_BUILD_VERSION });
      })
      .catch(function () {});
  });
}());
