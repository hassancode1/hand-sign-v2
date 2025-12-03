import { useState, useRef, useEffect } from 'react'

function App() {
  const webcamRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const audioRef = useRef<HTMLAudioElement>(null);
  const [interpretation, setInterpretation] = useState<string | null>(null);
  const [isWebcamActive, setIsWebcamActive] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const animationFrameRef = useRef<number | null>(null);

  const captureFrame = (): string | null => {
    const video = webcamRef.current;
    const canvas = canvasRef.current;
    
    if (!video || !canvas || video.readyState !== 4) {
      return null;
    }

    const ctx = canvas.getContext('2d');
    if (!ctx) return null;

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    ctx.drawImage(video, 0, 0);

    return canvas.toDataURL('image/jpeg', 0.8);
  };

  const sendFrame = () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      return;
    }

    const imageData = captureFrame();
    if (!imageData) return;

    const timestamp = Date.now() / 1000;
    
    wsRef.current.send(JSON.stringify({
      image: imageData,
      timestamp: timestamp
    }));
  };

  const startWebcam = () => {
    navigator.mediaDevices.getUserMedia({ video: true })
      .then(stream => {
        if (webcamRef.current) {
          webcamRef.current.srcObject = stream;
          webcamRef.current.play().then(() => {
            setIsWebcamActive(true);
            connectWebSocket();
          });
        }
      })
      .catch(console.error);
  };

  const connectWebSocket = () => {
    try {
      const ws = new WebSocket('ws://127.0.0.1:8000/cellsheet/ws/interpret-throttled');
      
      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('Received WebSocket message:', data); 
          
          if (data.success && data.interpretation) {
            setInterpretation(data.interpretation);

            if (data.audio && audioRef.current) {
              console.log('Audio data received, length:', data.audio.length); 
              console.log('Audio format:', data.audio_format); 
              
              try {
         
                const audioFormat = data.audio_format || 'mp3';
                const mimeType = `audio/${audioFormat}`;
                console.log('Using MIME type:', mimeType); 
                
                const base64Data = data.audio;
                
                const base64 = base64Data.includes(',') 
                  ? base64Data.split(',')[1] 
                  : base64Data;
                
                console.log('Base64 length after processing:', base64.length); 
                
                const binaryString = atob(base64);
                console.log('Binary string length:', binaryString.length); 
                
                const bytes = new Uint8Array(binaryString.length);
                for (let i = 0; i < binaryString.length; i++) {
                  bytes[i] = binaryString.charCodeAt(i);
                }
                
                // const blob = new Blob([bytes], { type: mimeType });
                const blob = new Blob([Uint8Array.from(atob(base64), c => c.charCodeAt(0))], {
                  type: 'audio/wav'  
              });
                console.log('Blob created, size:', blob.size, 'bytes'); 
                
                const audioUrl = URL.createObjectURL(blob);
                console.log('Audio URL created:', audioUrl); 
                
                audioRef.current.src = audioUrl;
                
                audioRef.current.play()
                  .then(() => {
                    console.log('Audio playback started successfully'); 
                  })
                  .catch(err => {
                    console.error('Error playing audio:', err);
                    console.error('Audio element state:', {
                      src: audioRef.current?.src,
                      readyState: audioRef.current?.readyState,
                      error: audioRef.current?.error
                    });
                  });
                
                audioRef.current.onended = () => {
                  console.log('Audio playback ended, cleaning up URL'); 
                  URL.revokeObjectURL(audioUrl);
                };
                
                audioRef.current.onerror = (e) => {
                  console.error('Audio element error:', e);
                  console.error('Audio error details:', audioRef.current?.error);
                };
                
              } catch (audioError) {
                console.error('Error processing audio:', audioError);
                if (audioError instanceof Error) {
                  console.error('Error stack:', audioError.stack);
                }
              }
            } else {
              if (!data.audio) {
                console.log('No audio data in response'); // DEBUG
              }
              if (!audioRef.current) {
                console.warn('Audio ref is null'); // DEBUG
              }
            }
          } else if (data.error) {
            console.error('Error from server:', data.error);
            setInterpretation(`Error: ${data.error}`);
          }
        } catch (e) {
          console.error('Error parsing message:', e);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setIsConnected(false);
        setInterpretation('Connection error. Make sure the backend is running on http://127.0.0.1:8000');
      };

      ws.onclose = (event) => {
        console.log('WebSocket disconnected', event.code, event.reason);
        setIsConnected(false);
        if (event.code !== 1000) {
          setInterpretation('Connection closed. Check if the backend is running.');
        }
      };

      wsRef.current = ws;
    } catch (error) {
      console.error('Failed to create WebSocket:', error);
      setIsConnected(false);
      setInterpretation('Failed to connect. Check the WebSocket URL.');
    }
  };

  const startFrameCapture = () => {
    const capture = () => {
      const video = webcamRef.current;
      const ws = wsRef.current;
      
      if (video && ws && ws.readyState === WebSocket.OPEN && video.readyState === 4) {
        sendFrame();
        animationFrameRef.current = requestAnimationFrame(capture);
      }
    };
    
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }
    capture();
  };

  const stopWebcam = () => {
    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
      animationFrameRef.current = null;
    }

    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }

    if (webcamRef.current) {
      const stream = webcamRef.current.srcObject as MediaStream;
      if (stream) {
        stream.getTracks().forEach(track => track.stop());
      }
      webcamRef.current.srcObject = null;
    }

    setIsWebcamActive(false);
    setIsConnected(false);
    setInterpretation(null);
  };

  useEffect(() => {
    if (isWebcamActive && isConnected) {
      startFrameCapture();
    } else {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
        animationFrameRef.current = null;
      }
    }
    
    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
        animationFrameRef.current = null;
      }
    };
  }, [isWebcamActive, isConnected]);

  return (
    <div className="h-full w-full p-10 mx-0 flex flex-col justify-center items-center mt-12">
      <div className="flex gap-4 mx-auto items-center justify-center mb-4">
        {!isWebcamActive && (
          <button 
            className="bg-blue-700 text-white p-2 rounded-md cursor-pointer hover:bg-blue-800" 
            onClick={startWebcam}
          >
            Start Signing
          </button>
        )}
        {isWebcamActive && (
          <button 
            className="bg-red-500 text-white p-2 rounded-md cursor-pointer hover:bg-red-600" 
            onClick={stopWebcam}
          >
            Stop Signing
          </button>
        )}
      </div>
      
      <div className="mb-4">
        {isConnected && (
          <div className="text-green-500 text-sm">Connected</div>
        )}
        {interpretation && (
          <div className="text-white text-2xl font-bold bg-gray-800 p-4 rounded-lg">
            {interpretation}
          </div>
        )}
      </div>

      <div className="relative">
        <video
          ref={webcamRef}
          autoPlay
          playsInline
          muted
          style={{
            display: isWebcamActive ? 'block' : 'none',
            width: 640,
            height: 480,
            borderRadius: '8px',
          }}
        />
        <canvas
          ref={canvasRef}
          style={{
            display: 'none',
          }}
        />
        <audio
          ref={audioRef}
          style={{
            display: 'none',
          }}
        />
      </div>
    </div>
  )
}

export default App
