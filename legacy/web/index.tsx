/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */
import { GoogleGenAI, Modality } from '@google/genai';
import { useEffect, useRef, useState } from 'react';
import ReactDOM from 'react-dom/client';

function ImageComparisonSlider({ before, after }: { before: string, after: string }) {
  const [sliderPosition, setSliderPosition] = useState(50);
  const imageContainerRef = useRef<HTMLDivElement>(null);

  const handleMove = (clientX: number) => {
    if (!imageContainerRef.current) return;
    const rect = imageContainerRef.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(clientX - rect.left, rect.width));
    const percent = (x / rect.width) * 100;
    setSliderPosition(percent);
  };

  const handleTouchMove = (e: React.TouchEvent<HTMLDivElement>) => {
    handleMove(e.touches[0].clientX);
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.buttons !== 1) return;
    handleMove(e.clientX);
  };

  return (
    <div
      ref={imageContainerRef}
      className="comparison-slider"
      onMouseMove={handleMouseMove}
      onTouchMove={handleTouchMove}
      onMouseDown={handleMouseMove}
    >
      <div
        className="comparison-item top"
        style={{ clipPath: `inset(0 ${100 - sliderPosition}% 0 0)` }}
      >
        <img src={after} alt="Simulated smile" draggable="false" />
        <div className="label after-label">After</div>
      </div>
      <div className="comparison-item bottom">
        <img src={before} alt="Original smile" draggable="false" />
         <div className="label before-label">Before</div>
      </div>
      <div
        className="slider-line"
        style={{ left: `${sliderPosition}%` }}
      >
        <div className="slider-handle"></div>
      </div>
    </div>
  );
}

const loadingMessages = [
  "Analyzing smile structure...",
  "Calibrating virtual tools...",
  "Applying aesthetic enhancements...",
  "Finalizing your new smile...",
];

function LoadingSpinner() {
  const [message, setMessage] = useState(loadingMessages[0]);

  useEffect(() => {
    let index = 0;
    const interval = setInterval(() => {
      index = (index + 1) % loadingMessages.length;
      setMessage(loadingMessages[index]);
    }, 2000);
    return () => clearInterval(interval);
  }, []);


  return (
    <div className="loading-container" aria-live="polite">
      <svg className="spinner" viewBox="0 0 50 50">
        <circle className="path" cx="25" cy="25" r="20" fill="none" strokeWidth="5"></circle>
      </svg>
      <p className="loading-text">Generating Simulation</p>
      <p className="loading-subtext">{message}</p>
    </div>
  );
}


function App() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [capturedImage, setCapturedImage] = useState<string | null>(null);
  const [fixedImage, setFixedImage] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [patientId, setPatientId] = useState('');
  const [procedures, setProcedures] = useState({
    ortho: true,
    veneers: true,
  });

  const handleProcedureChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const { name, checked } = event.target;
    setProcedures(prev => ({ ...prev, [name]: checked }));
  };

  const startCamera = async () => {
    setCapturedImage(null);
    setFixedImage(null);
    setError(null);
    if (fileInputRef.current) {
        fileInputRef.current.value = "";
    }
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user' } });
      setStream(mediaStream);
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }
    } catch (err) {
      console.error("Error accessing camera: ", err);
      setError("Camera access denied. Please enable camera permissions in your browser settings.");
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }
  };

  useEffect(() => {
    // Don't start camera automatically in a professional context
  }, []);

  const handleCapture = async () => {
    if (videoRef.current) {
      const canvas = document.createElement('canvas');
      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;
      const context = canvas.getContext('2d');
      if (context) {
        context.translate(canvas.width, 0);
        context.scale(-1, 1);
        context.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
        const dataUrl = canvas.toDataURL('image/png');
        setCapturedImage(dataUrl);
        stopCamera();
      }
    }
  };
  
  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const dataUrl = e.target?.result as string;
        setCapturedImage(dataUrl);
        stopCamera();
      };
      reader.readAsDataURL(file);
    }
  };

  const handleRunSimulation = async () => {
    if (!capturedImage) return;
    setIsLoading(true);
    setError(null);
    await fixSmile(capturedImage);
  };

  const fixSmile = async (imageDataUrl: string) => {
    try {
      const base64Data = imageDataUrl.split(',')[1];

      const buildPrompt = () => {
        const parts = [];
        if (procedures.veneers) {
          parts.push("whitening, as if with porcelain veneers");
        }
        if (procedures.ortho) {
            parts.push("perfectly aligned and straight, simulating an orthodontic procedure");
        }

        if (parts.length === 0) {
            return 'Make the teeth in this photo look professionally improved. Ensure the rest of the image remains natural and unchanged.';
        }

        let prompt = `Simulate a dental procedure on the teeth in this photo to make them look ${parts.join(' and ')}.`;
        prompt += ' The final result should look realistic and natural. Do not alter any other part of the face or background.';
        return prompt;
      };

      const promptText = buildPrompt();
      
      const ai = new GoogleGenAI({ apiKey: process.env.API_KEY });
      const response = await ai.models.generateContent({
        model: 'gemini-2.5-flash-image-preview',
        contents: {
          parts: [
            {
              inlineData: {
                data: base64Data,
                mimeType: 'image/png',
              },
            },
            {
              text: promptText,
            },
          ],
        },
        config: {
          responseModalities: [Modality.IMAGE, Modality.TEXT],
        },
      });

      for (const part of response.candidates[0].content.parts) {
        if (part.inlineData) {
          const fixedBase64 = part.inlineData.data;
          setFixedImage(`data:image/png;base64,${fixedBase64}`);
          return;
        }
      }
      throw new Error("No image was returned from the API.");
    } catch (err) {
      console.error("Error fixing smile: ", err);
      setError("Sorry, the simulation could not be completed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewSimulation = () => {
    setCapturedImage(null);
    setFixedImage(null);
    setPatientId('');
    setError(null);
    setProcedures({ ortho: true, veneers: true });
    stopCamera();
  };

  const handleRetake = () => {
     setCapturedImage(null);
     setFixedImage(null);
     setError(null);
  }
  
  const handleDownload = () => {
    if (!fixedImage) return;
    const link = document.createElement('a');
    link.href = fixedImage;
    const fileName = patientId 
      ? `smile-simulation-${patientId.replace(/\s+/g, '_')}.png` 
      : 'smile-simulation.png';
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };


  const renderContent = () => {
    if (isLoading) {
      return <LoadingSpinner />;
    }
    if (error) {
      return (
        <div className="results-container">
          <p className="error-message">{error}</p>
          <button onClick={handleNewSimulation}>New Simulation</button>
        </div>
      );
    }
    if (fixedImage && capturedImage) {
      return (
        <div className="results-container">
          <h2>Simulation Complete</h2>
          {patientId && <p className="patient-display">Simulation for: <strong>{patientId}</strong></p>}
          <p>Drag the slider to reveal the potential outcome.</p>
          <ImageComparisonSlider before={capturedImage} after={fixedImage} />
          <div className="button-group">
            <button onClick={handleNewSimulation}>New Simulation</button>
            <button onClick={handleDownload} className="secondary">
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              Download Result
            </button>
          </div>
        </div>
      );
    }
    if (capturedImage) {
      const isButtonDisabled = !procedures.ortho && !procedures.veneers;
      return (
        <div className="confirmation-container">
          <h2>Step 2: Configure Simulation</h2>
           {patientId && <p className="patient-display">Patient: <strong>{patientId}</strong></p>}
          <img src={capturedImage} alt="Patient photo" className="confirmation-image"/>
          
          <div className="treatment-options">
            <h3>Select Procedures to Simulate</h3>
            <div className="procedure-selection">

              <div className="procedure-option">
                <input type="checkbox" id="ortho" name="ortho" checked={procedures.ortho} onChange={handleProcedureChange} />
                <label htmlFor="ortho">
                  <div className="procedure-icon">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 8h14M5 16h14M10 3v18M14 3v18"/></svg>
                  </div>
                  <h4>Orthodontic Alignment</h4>
                  <p>Virtually straighten and align teeth.</p>
                </label>
              </div>

              <div className="procedure-option">
                <input type="checkbox" id="veneers" name="veneers" checked={procedures.veneers} onChange={handleProcedureChange} />
                <label htmlFor="veneers">
                  <div className="procedure-icon">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2z"/></svg>
                  </div>
                  <h4>Veneer Simulation</h4>
                  <p>Brighten and perfect tooth shape.</p>
                </label>
              </div>

            </div>
          </div>
          
          <div className="button-group">
            <button onClick={handleRetake} className="secondary">Retake</button>
            <button onClick={handleRunSimulation} disabled={isButtonDisabled}>Run Simulation</button>
          </div>
        </div>
      );
    }
    return (
      <div className="input-selection">
        <h2>Step 1: Capture Patient Photo</h2>
         <div className="patient-info">
          <label htmlFor="patientId">Patient Name / ID (Optional)</label>
          <input
            type="text"
            id="patientId"
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            placeholder="e.g., Jane Doe"
          />
        </div>
        {stream ? (
          <div className="camera-container">
            <video ref={videoRef} autoPlay playsInline muted className="camera-feed"></video>
            <div className="camera-overlay">
              <div className="circle-guide"></div>
            </div>
            <p className="instruction">Position patient's smile in the circle.</p>
             <button onClick={handleCapture} disabled={!stream} aria-label="Take a picture">
              Capture Photo
            </button>
          </div>
        ) : (
          <div className="start-buttons">
            <button onClick={startCamera}>
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path><circle cx="12" cy="13" r="4"></circle></svg>
              Start Camera
            </button>
            <p className="divider">or</p>
            <input 
              type="file" 
              ref={fileInputRef}
              onChange={handleFileChange} 
              accept="image/png, image/jpeg" 
              style={{ display: 'none' }} 
              id="upload-button"
            />
            <label htmlFor="upload-button" className="button secondary">
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21.2 15c.7-1.2 1-2.5.7-3.9-.6-2.4-2.4-4.2-4.8-4.8-.4-.1-.8-.2-1.2-.2-1.4 0-2.7.5-3.8 1.4-1.3-.8-2.8-1-4.3-.6-2.3.6-4 2.4-4.6 4.6-.3 1.4 0 2.8.8 4"/></svg>
              Upload from Device
            </label>
          </div>
        )}
      </div>
    );
  };

  return (
    <>
      <div className="container">
        <header>
          <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M12 22C6.477 22 2 17.523 2 12S6.477 2 12 2s10 4.477 10 10-4.477 10-10 10zM7 14c.5-1 1.5-2 5-2s4.5 1 5 2"/></svg>
          <h1>Smile Design Studio</h1>
          <p>A Visual Consultation Tool for Dental Professionals</p>
        </header>
        <main>
          {renderContent()}
        </main>
      </div>
       <footer>
        <p>Powered by Gemini AI</p>
      </footer>
    </>
  );
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);