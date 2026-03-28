```
Get Access Token

curl -X 'POST' \
  'http://127.0.0.1:8000/auth/login' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "username": "adminuser",
  "password": "password123"
}'

```

Get Task

```

curl -X 'GET' \
  'http://127.0.0.1:8000/tasks' \
  -H 'accept: application/json' \
  -H 'Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJIbVlWak1uYTR5ZFFzUDEtb2NtZWVIcFc4QzhROWJyeVI5OGNsbGNZWlY4In0.eyJleHAiOjE3NzQxMTYyNTAsImlhdCI6MTc3NDExNTk1MCwianRpIjoiMWI5YmRiNzEtOTBkNy00N2E4LWFkYTctMzI5ZmNiMWVhN2ViIiwiaXNzIjoiaHR0cDovL2xvY2FsaG9zdDo4MDgwL3JlYWxtcy90YXNrLW1hbmFnZW1lbnQiLCJhdWQiOiJhY2NvdW50Iiwic3ViIjoiYjI5MzY1NTItY2VjYy00NmM2LWEzZTktYzZlNjk5MjQ5ZGEyIiwidHlwIjoiQmVhcmVyIiwiYXpwIjoidGFzay1hcGkiLCJzZXNzaW9uX3N0YXRlIjoiMThmMGMwN2ItYjgyMS00NzZjLTk2ZTctMTg1NjM5MmI2YTIxIiwiYWNyIjoiMSIsImFsbG93ZWQtb3JpZ2lucyI6WyJodHRwOi8vbG9jYWxob3N0OjgwMDAiXSwicmVhbG1fYWNjZXNzIjp7InJvbGVzIjpbImRlZmF1bHQtcm9sZXMtdGFzay1tYW5hZ2VtZW50IiwibWFuYWdlciIsIm9mZmxpbmVfYWNjZXNzIiwiYWRtaW4iLCJ1bWFfYXV0aG9yaXphdGlvbiIsInVzZXIiXX0sInJlc291cmNlX2FjY2VzcyI6eyJ0YXNrLWFwaSI6eyJyb2xlcyI6WyJ0YXNrOmRlbGV0ZSIsInRhc2s6cmVhZCIsInRhc2s6YXNzaWduIiwidGFzazpjcmVhdGUiXX0sImFjY291bnQiOnsicm9sZXMiOlsibWFuYWdlLWFjY291bnQiLCJtYW5hZ2UtYWNjb3VudC1saW5rcyIsInZpZXctcHJvZmlsZSJdfX0sInNjb3BlIjoicHJvZmlsZSBlbWFpbCIsInNpZCI6IjE4ZjBjMDdiLWI4MjEtNDc2Yy05NmU3LTE4NTYzOTJiNmEyMSIsImVtYWlsX3ZlcmlmaWVkIjpmYWxzZSwibmFtZSI6IkFkbWluIFVzZXIiLCJwcmVmZXJyZWRfdXNlcm5hbWUiOiJhZG1pbnVzZXIiLCJnaXZlbl9uYW1lIjoiQWRtaW4iLCJmYW1pbHlfbmFtZSI6IlVzZXIiLCJlbWFpbCI6ImFkbWludXNlckBleGFtcGxlLmNvbSJ9.cmoQWuuEv7_u9ti4_vR6lEerwBMhewc7ihVu5VUmPYzImaSAwvFkQ2ZYf6wY5nFzjKxftich852EI0_yhkOW7luWh2Fnl6gRdO0mBt4cyI37pGlvct-zonylt3ZnUMo5-tT96Y-hFEqRaQhOFJjDp9g6IbFf7-Yw4ZppbF228YJmeh8eBu1mGmV0vyQywSxwsXoa_nT1hsvG5YD3d_kIfIdu4jdK09mpxjVkouHy3tsrn0a_lf19h88pVScMDloO3Ld1Ubqmcsd4xFUB68i5LUaBEn-ZPRkpouMPm-xkqqYunpmOxU52_LU_cBKwgoSA_XzKNH1k7UzK9T3ysMftGw'

```

Register a new user

```

curl -X 'POST' \
  'http://127.0.0.1:8000/auth/register' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "username": "Buddhika",
  "email": "buddhika@example.com",
  "first_name": "buddhika",
  "last_name": "jayakodi",
  "password": "pass123"
}'

```