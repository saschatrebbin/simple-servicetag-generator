# set base image (host OS)
FROM python:3.14-slim

# set the working directory in the container
WORKDIR /code

# copy the content of the local src directory to the working directory
COPY app/requirements.txt .

# copy the content of the local src directory to the working directory
#COPY app/bottle.py .

# copy the content of the local src directory to the working directory
COPY app/simple-servicetag-generator.py .
COPY app/app_resources.py .
COPY app/generators.py .
COPY app/diagnostics.py .
COPY app/diagnostic_checks.py .
COPY app/validation.py .
COPY app/wordlists.py .
COPY app/wordlist_catalog.py .
COPY app/wordlists/ ./wordlists/
COPY app/errors.py .
COPY app/formats.py .
COPY app/api-help.json .
COPY app/templates/ ./templates/

# install dependencies
RUN pip3 install -r requirements.txt

# command to run on container start
CMD [ "python", "./simple-servicetag-generator.py" ] 
