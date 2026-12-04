# ClusterFuzzLite build image for the Python fuzz targets under fuzz/.
# base-builder-python ships atheris + the compile_python_fuzzer helper.
FROM gcr.io/oss-fuzz-base/base-builder-python:v1
RUN pip3 install --no-cache-dir atheris
COPY . $SRC/soar-ransomware-lab
WORKDIR $SRC/soar-ransomware-lab
COPY .clusterfuzzlite/build.sh $SRC/build.sh
