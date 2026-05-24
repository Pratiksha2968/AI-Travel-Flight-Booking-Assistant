#!/bin/bash

# Stop script for AI Travel Booking Assistant

echo "Stopping AI Travel Booking Assistant..."

# Find and kill Flask processes
pkill -f "python.*run.py" 2>/dev/null

# Kill any process on port 5000
lsof -ti:5000 | xargs kill -9 2>/dev/null

echo "Application stopped."
