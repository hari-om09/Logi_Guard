/* ============================================
   LOGIGUARD MODULE 3: HARDWARE FINGERPRINTING
   ============================================ */

const DeviceTelemetry = {
    
    // 1. Quietly harvest all available hardware and browser data
async captureMetrics() {
        let gpuVendor = 'unknown', gpuRenderer = 'unknown';
        let canvasHash = 'unknown', audioHash = 'unknown';
        let installedFonts = [];

        try {
            // 1. GPU EXTRACTION
            const canvas3d = document.createElement('canvas');
            const gl = canvas3d.getContext('webgl');
            if (gl) {
                const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
                if (debugInfo) {
                    gpuVendor = gl.getParameter(debugInfo.UNMASKED_VENDOR_WEBGL);
                    gpuRenderer = gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL);
                }
            }

            // 2. CANVAS FINGERPRINTING
            const canvas2d = document.createElement('canvas');
            const ctx = canvas2d.getContext('2d');
            ctx.textBaseline = 'alphabetic';
            ctx.fillStyle = '#f60';
            ctx.fillRect(125, 1, 62, 20);
            ctx.fillStyle = '#069';
            ctx.font = "14px 'Arial'";
            ctx.fillText('LogiGuard_Auth_2026', 2, 15);
            canvasHash = canvas2d.toDataURL(); 

            // 3. AUDIO FINGERPRINTING (The Silent Oscillator)
            try {
                const audioCtx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(1, 44100, 44100);
                const oscillator = audioCtx.createOscillator();
                const compressor = audioCtx.createDynamicsCompressor();
                oscillator.type = 'triangle';
                oscillator.frequency.setValueAtTime(10000, audioCtx.currentTime);
                oscillator.connect(compressor);
                compressor.connect(audioCtx.destination);
                oscillator.start(0);
                const renderedBuffer = await audioCtx.startRendering();
                // Hash the microscopic audio array differences
                audioHash = renderedBuffer.getChannelData(0).slice(4500, 4550).join(',');
            } catch (e) { console.warn("Audio API blocked"); }

            // 4. FONT ENUMERATION (Measuring hidden text widths)
            const baseFonts = ['monospace', 'sans-serif', 'serif'];
            const testFonts = ['Arial', 'Calibri', 'Comic Sans MS', 'Consolas', 'Courier New', 'Georgia', 'Impact', 'Palatino', 'Roboto', 'Times New Roman', 'Trebuchet MS', 'Verdana', 'Ubuntu'];
            
            const span = document.createElement('span');
            span.innerHTML = 'mmmmmmmmmmlli';
            span.style.position = 'absolute';
            span.style.left = '-9999px';
            span.style.fontSize = '72px';
            document.body.appendChild(span);

            for (const font of testFonts) {
                let detected = false;
                for (const baseFont of baseFonts) {
                    span.style.fontFamily = baseFont;
                    const defaultWidth = span.offsetWidth;
                    span.style.fontFamily = `"${font}", ${baseFont}`;
                    if (span.offsetWidth !== defaultWidth) {
                        detected = true;
                        break;
                    }
                }
                if (detected) installedFonts.push(font);
            }
            document.body.removeChild(span);

        } catch (e) { console.warn("Advanced telemetry blocked by browser.", e); }

        // Assemble the Ultimate Payload
        const rawData = {
            cpu_cores: navigator.hardwareConcurrency || 'unknown',
            ram_gb: navigator.deviceMemory || 'unknown',
            platform: navigator.platform,
            gpu_vendor: gpuVendor,
            gpu_renderer: gpuRenderer,
            screen: `${window.screen.width}x${window.screen.height}x${window.screen.colorDepth}`,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            canvas_signature: canvasHash,
            audio_signature: audioHash,
            fonts_detected: installedFonts.join(',')
        };

        return rawData;
    },

    // 2. Cryptographically hash the data using SHA-256
    async generateHash(dataObject) {
        // Convert the JSON object to a string
        const dataString = JSON.stringify(dataObject);
        
        // Encode as UTF-8
        const msgBuffer = new TextEncoder().encode(dataString);
        
        // Hash using the native browser Crypto API (Requires HTTPS or localhost)
        const hashBuffer = await crypto.subtle.digest('SHA-256', msgBuffer);
        
        // Convert the raw buffer into a readable Hex String
        const hashArray = Array.from(new Uint8Array(hashBuffer));
        const hashHex = hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
        
        return hashHex;
    },

    // 3. Master function to execute the full pipeline
    async getHardwareFingerprint() {
        console.log("🕵️‍♂️ Initiating Hardware Telemetry Scan...");
        const metrics = await this.captureMetrics();
        const hash = await this.generateHash(metrics);
        
        console.log("✅ Telemetry Captured:", metrics);
        console.log("🔐 Generated Hardware Hash (Node ID):", hash);
        
        return {
            raw_metrics: metrics,
            node_hash: hash
        };
    }
};