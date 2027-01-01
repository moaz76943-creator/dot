// Original adapter. Called only by this explicit visual lab fixture.
export function applyPlannedPose(camera,pose) {
  if(!pose?.safe) throw new RangeError("cannot apply unsafe camera pose");
  camera.position.set(...pose.position);
  camera.up.set(...pose.up);
  camera.fov=pose.fovY;camera.aspect=pose.aspect;camera.near=pose.near;camera.far=pose.far;
  camera.lookAt(...pose.target);camera.updateProjectionMatrix();
  camera.projectionMatrix.elements[8]=-pose.opticalShiftNDC[0];
  camera.projectionMatrix.elements[9]=-pose.opticalShiftNDC[1];
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  camera.updateMatrixWorld(true);
}
