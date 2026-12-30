"use client";

import React, { useState, useRef, useEffect } from "react";
import { Loader2, Headphones, Play, Pause, VolumeX, Volume2 } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { supabase } from "@/lib/supabase";
import { runtimeApiClient } from "@/lib/api/runtime";
import type { AudioVoice } from "@/lib/api/types";

interface AudioPlayerCardProps {
  articleId: string;
  articleTitle: string;
  articleTopic: string | null;
  supportedVoices: AudioVoice[] | undefined;
}

const formatTime = (time: number) => {
  if (isNaN(time) || !isFinite(time)) return "00:00";
  const minutes = Math.floor(time / 60);
  const seconds = Math.floor(time % 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
};

export const AudioPlayerCard = React.memo(({
  articleId,
  articleTitle,
  articleTopic,
  supportedVoices,
}: AudioPlayerCardProps) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioVoice, setAudioVoice] = useState("en-US-AriaNeural");
  const [audioSpeed, setAudioSpeed] = useState(1.0);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1.0);
  const [isMuted, setIsMuted] = useState(false);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const isPlayingRef = useRef(false);

  const isDurationValid = duration && isFinite(duration) && duration > 0;

  // Handle Play/Pause
  const handlePlayPause = () => {
    if (!audioRef.current) {
      const audio = new Audio();
      audioRef.current = audio;
      audio.volume = isMuted ? 0 : volume;
      audio.playbackRate = audioSpeed;

      audio.addEventListener("play", () => {
        setIsPlaying(true);
        if (typeof window !== "undefined" && "mediaSession" in navigator) {
          navigator.mediaSession.playbackState = "playing";
        }
      });
      audio.addEventListener("pause", () => {
        setIsPlaying(false);
        if (typeof window !== "undefined" && "mediaSession" in navigator) {
          navigator.mediaSession.playbackState = "paused";
        }
      });
      audio.addEventListener("waiting", () => setAudioLoading(true));
      audio.addEventListener("playing", () => setAudioLoading(false));
      audio.addEventListener("loadedmetadata", () => {
        setDuration(audio.duration);
        setAudioLoading(false);
        if (typeof window !== "undefined" && "mediaSession" in navigator && audio.duration && isFinite(audio.duration) && audio.duration > 0) {
          try {
            navigator.mediaSession.setPositionState({
              duration: audio.duration,
              playbackRate: audio.playbackRate,
              position: audio.currentTime,
            });
          } catch (e) {
            console.error("Error setting MediaSession position state:", e);
          }
        }
      });
      audio.addEventListener("timeupdate", () => {
        setCurrentTime(audio.currentTime);
        if (typeof window !== "undefined" && "mediaSession" in navigator && audio.duration && isFinite(audio.duration) && audio.duration > 0) {
          try {
            navigator.mediaSession.setPositionState({
              duration: audio.duration,
              playbackRate: audio.playbackRate,
              position: audio.currentTime,
            });
          } catch {
            // Ignore temporary position state errors during seeking
          }
        }
      });
      audio.addEventListener("ended", () => {
        setIsPlaying(false);
        setCurrentTime(0);
        if (typeof window !== "undefined" && "mediaSession" in navigator) {
          navigator.mediaSession.playbackState = "none";
        }
      });
      audio.addEventListener("error", (e) => {
        console.error("Audio stream error:", e);
        setAudioLoading(false);
        setIsPlaying(false);
      });

      setAudioLoading(true);
      void supabase.auth.getSession().then(({ data: { session } }) => {
        const token = session?.access_token;
        audio.src = runtimeApiClient().getAudioUrl(articleId, audioVoice, audioSpeed, token);
        audio.play().catch((err) => {
          console.error("Failed to play audio stream:", err);
          setAudioLoading(false);
        });
      });
    } else {
      if (isPlaying) {
        audioRef.current.pause();
      } else {
        audioRef.current.play().catch((err) => {
          console.error("Failed to play audio:", err);
        });
      }
    }
  };

  // Seek handler
  const handleSeek = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (audioRef.current && isDurationValid) {
      const newTime = parseFloat(e.target.value);
      audioRef.current.currentTime = newTime;
      setCurrentTime(newTime);
    }
  };

  // Volume Change
  const handleVolumeChange = (v: number) => {
    setVolume(v);
    const muted = v === 0;
    setIsMuted(muted);
    if (audioRef.current) {
      audioRef.current.volume = v;
      audioRef.current.muted = muted;
    }
  };

  // Toggle Mute
  const toggleMute = () => {
    const nextMute = !isMuted;
    setIsMuted(nextMute);
    if (audioRef.current) {
      audioRef.current.muted = nextMute;
      audioRef.current.volume = nextMute ? 0 : volume;
    }
  };

  // Re-load audio on voice or speed change
  useEffect(() => {
    if (audioRef.current) {
      const wasPlaying = isPlayingRef.current;
      audioRef.current.pause();
      setAudioLoading(true);
      audioRef.current.playbackRate = audioSpeed;
      
      void supabase.auth.getSession().then(({ data: { session } }) => {
        const token = session?.access_token;
        if (audioRef.current) {
          audioRef.current.src = runtimeApiClient().getAudioUrl(articleId, audioVoice, audioSpeed, token);
          if (wasPlaying) {
            audioRef.current.play().catch((err) => {
              console.error("Failed to auto-resume playback after settings change:", err);
              setAudioLoading(false);
            });
          } else {
            setAudioLoading(false);
          }
        }
      });
    }
  }, [audioVoice, audioSpeed, articleId]);

  useEffect(() => {
    isPlayingRef.current = isPlaying;
  }, [isPlaying]);

  // Clean up on unmount
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  // Update Media Session Metadata when article changes
  useEffect(() => {
    if (typeof window !== "undefined" && "mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({
        title: articleTitle,
        artist: "IELTS Reading Coach",
        album: articleTopic || "Reading",
        artwork: [
          { src: "/favicon.ico", sizes: "64x64", type: "image/x-icon" }
        ]
      });

      navigator.mediaSession.setActionHandler("play", () => {
        if (audioRef.current && !isPlayingRef.current) {
          audioRef.current.play().catch((err) => console.error("MediaSession play error:", err));
        }
      });
      navigator.mediaSession.setActionHandler("pause", () => {
        if (audioRef.current && isPlayingRef.current) {
          audioRef.current.pause();
        }
      });
      navigator.mediaSession.setActionHandler("seekto", (details) => {
        if (audioRef.current && details.seekTime !== undefined) {
          audioRef.current.currentTime = details.seekTime;
          setCurrentTime(details.seekTime);
        }
      });
    }
  }, [articleTitle, articleTopic]);

  return (
    <Card className="border border-primary/15 bg-card/60 backdrop-blur-sm shadow-md rounded-lg overflow-hidden transition-all duration-300 hover:shadow-lg">
      <CardContent className="p-4 md:p-6 space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          {/* Left section: Title & Info */}
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center rounded-full bg-primary/10 p-3 text-primary">
              <Headphones className="size-6" />
            </div>
            <div>
              <h3 className="font-bold text-base text-foreground tracking-tight flex items-center gap-1.5">
                Audio Reader
                {audioLoading && (
                  <Loader2 className="size-3.5 animate-spin text-primary" />
                )}
              </h3>
              <p className="text-xs text-muted-foreground font-medium">
                Listen to this article with natural AI voices
              </p>
            </div>
          </div>

          {/* Right section: Voice Selection & Playback speed */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Voice selector */}
            <div className="flex flex-col gap-1 w-full sm:w-52">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Voice</label>
              <Select value={audioVoice} onValueChange={setAudioVoice}>
                <SelectTrigger className="h-9 bg-background/50 border-primary/20 hover:border-primary/40 focus:ring-primary">
                  <SelectValue placeholder="Select voice" />
                </SelectTrigger>
                <SelectContent>
                  {supportedVoices && supportedVoices.length > 0 ? (
                    supportedVoices.map((voice) => (
                      <SelectItem key={voice.id} value={voice.id}>
                        {voice.name}
                      </SelectItem>
                    ))
                  ) : (
                    <>
                      <SelectItem value="en-US-AriaNeural">American (Female - Aria)</SelectItem>
                      <SelectItem value="en-US-GuyNeural">American (Male - Guy)</SelectItem>
                      <SelectItem value="en-GB-SoniaNeural">British (Female - Sonia)</SelectItem>
                      <SelectItem value="en-GB-RyanNeural">British (Male - Ryan)</SelectItem>
                      <SelectItem value="en-AU-NatashaNeural">Australian (Female - Natasha)</SelectItem>
                      <SelectItem value="en-AU-WilliamNeural">Australian (Male - William)</SelectItem>
                    </>
                  )}
                </SelectContent>
              </Select>
            </div>

            {/* Speed selector */}
            <div className="flex flex-col gap-1 w-24">
              <label className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">Speed</label>
              <Select value={String(audioSpeed)} onValueChange={(v) => setAudioSpeed(parseFloat(v))}>
                <SelectTrigger className="h-9 bg-background/50 border-primary/20 hover:border-primary/40 focus:ring-primary">
                  <SelectValue placeholder="1.0x" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="0.75">0.75x</SelectItem>
                  <SelectItem value="0.9">0.9x</SelectItem>
                  <SelectItem value="1.0">1.0x</SelectItem>
                  <SelectItem value="1.1">1.1x</SelectItem>
                  <SelectItem value="1.2">1.2x</SelectItem>
                  <SelectItem value="1.3">1.3x</SelectItem>
                  <SelectItem value="1.5">1.5x</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Playback Control Button */}
            <div className="flex items-end self-end h-9">
              <Button
                type="button"
                onClick={handlePlayPause}
                disabled={audioLoading && !audioRef.current}
                className="rounded-full size-10 flex items-center justify-center p-0 hover:scale-105 active:scale-95 transition-transform"
              >
                {isPlaying ? (
                  <Pause className="size-5 fill-current" />
                ) : (
                  <Play className="size-5 fill-current ml-0.5" />
                )}
              </Button>
            </div>
          </div>
        </div>

        {/* Time & Progress Section */}
        <div className="space-y-1 pt-2">
          <div className="flex items-center gap-3">
            <span className="text-xs font-semibold text-muted-foreground font-mono w-10 text-right">
              {formatTime(currentTime)}
            </span>
            <div className="relative flex-1 group">
              <input
                type="range"
                min={0}
                max={isDurationValid ? duration : 100}
                value={isDurationValid ? currentTime : 0}
                onChange={handleSeek}
                disabled={!isDurationValid}
                className={`w-full h-1.5 rounded-lg appearance-none bg-primary/10 accent-primary focus:outline-none transition-all ${
                  isDurationValid ? "cursor-pointer" : "cursor-not-allowed opacity-50"
                }`}
                style={{
                  background: isDurationValid
                    ? `linear-gradient(to right, hsl(var(--primary)) 0%, hsl(var(--primary)) ${
                        (currentTime / duration) * 100
                      }%, hsla(var(--primary) / 0.1) ${
                        (currentTime / duration) * 100
                      }%, hsla(var(--primary) / 0.1) 100%)`
                    : "hsla(var(--primary) / 0.1)"
                }}
              />
            </div>
            <span className="text-xs font-semibold text-muted-foreground font-mono w-10">
              {isDurationValid ? formatTime(duration) : "--:--"}
            </span>
          </div>

          {/* Volume Control */}
          <div className="flex items-center justify-end gap-2 pr-10">
            <Button
              type="button"
              size="icon"
              variant="ghost"
              className="size-7 text-muted-foreground hover:text-foreground"
              onClick={toggleMute}
            >
              {isMuted ? (
                <VolumeX className="size-4 text-destructive" />
              ) : (
                <Volume2 className="size-4" />
              )}
            </Button>
            <input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={isMuted ? 0 : volume}
              onChange={(e) => handleVolumeChange(parseFloat(e.target.value))}
              className="w-20 h-1 rounded-lg appearance-none cursor-pointer bg-primary/10 accent-primary focus:outline-none"
              style={{
                background: `linear-gradient(to right, hsl(var(--primary)) 0%, hsl(var(--primary)) ${
                  (isMuted ? 0 : volume) * 100
                }%, hsla(var(--primary) / 0.1) ${
                  (isMuted ? 0 : volume) * 100
                }%, hsla(var(--primary) / 0.1) 100%)`
              }}
            />
          </div>
        </div>
      </CardContent>
    </Card>
  );
});

AudioPlayerCard.displayName = "AudioPlayerCard";
